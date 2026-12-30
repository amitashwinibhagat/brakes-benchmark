#!/usr/bin/env python3
"""Convert a PEFT LoRA adapter (AutoScientist checkpoint) to MLX-VLM format.

AutoScientist downloads a PEFT archive:
    adapter_config.json
    adapter_model.safetensors
    ...
MLX-VLM expects an adapter directory with:
    adapter_config.json   (MLX schema: lora_parameters.rank/scale/keys)
    adapters.safetensors  (keys: <mlx module path>.lora_a / .lora_b)

This script maps PEFT LoRA modules to MLX module paths by matching the layer
suffix (e.g. layers.31.self_attn.q_proj), validates shapes against the MLX base,
transposes the low-rank matrices, and optionally loads the result with MLX to
verify and run a tiny generation smoke test.

Usage:
  python scripts/convert_peft_to_mlx.py \
      --peft-dir data/checkpoint \
      --base-model ~/.brakes/models/Qwen3.5-4B-MLX-4bit \
      --out data/checkpoint_mlx
"""

from __future__ import annotations

import argparse
import json
import math
import re
import shutil
import sys
from pathlib import Path

import numpy as np
from safetensors import safe_open


def load_peft_config(peft_dir: Path) -> dict:
    cfg_path = peft_dir / "adapter_config.json"
    if not cfg_path.is_file():
        raise SystemExit(f"adapter_config.json not found in {peft_dir}")
    cfg = json.loads(cfg_path.read_text())
    cfg.setdefault("peft_type", "LORA")
    return cfg


def adapter_weight_files(peft_dir: Path) -> list[Path]:
    preferred = sorted(peft_dir.glob("adapter_model*.safetensors"))
    if preferred:
        return preferred
    files = sorted(p for p in peft_dir.glob("*.safetensors") if "adapter" in p.name.lower())
    if not files:
        raise SystemExit(f"No adapter safetensors found in {peft_dir}")
    return files


def read_peft_weights(files: list[Path]) -> dict[str, np.ndarray]:
    out: dict[str, np.ndarray] = {}
    for f in files:
        with safe_open(str(f), framework="numpy") as sf:
            for k in sf.keys():
                out[k] = sf.get_tensor(k)
    return out


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("--peft-dir", required=True)
    parser.add_argument("--base-model", required=True)
    parser.add_argument("--out", required=True)
    parser.add_argument("--verify", action=argparse.BooleanOptionalAction, default=True)
    parser.add_argument("--max-keys-shown", type=int, default=8)
    args = parser.parse_args()

    peft_dir = Path(args.peft_dir).expanduser().resolve()
    base_model = str(Path(args.base_model).expanduser())
    out_dir = Path(args.out).expanduser().resolve()
    cfg = load_peft_config(peft_dir)
    print("PEFT config:", {k: cfg.get(k) for k in (
        "peft_type", "task_type", "r", "lora_alpha", "lora_dropout", "target_modules",
        "use_rslora", "fan_in_fan_out", "modules_to_save", "base_model_name_or_path",
    )})

    r = int(cfg.get("r") or cfg.get("rank"))
    alpha = float(cfg.get("lora_alpha", r))
    if cfg.get("use_rslora"):
        scale = alpha / math.sqrt(r)
    else:
        scale = alpha / r
    print(f"rank={r} alpha={alpha} → MLX scale={scale:.6f}")

    weight_files = adapter_weight_files(peft_dir)
    print("adapter weight files:", [str(p.name) for p in weight_files])
    weights = read_peft_weights(weight_files)
    print("PEFT tensors:", len(weights))
    for k in list(weights)[: args.max_keys_shown]:
        print("  sample:", k, weights[k].shape)

    # Load base model structure only (this is also our mapping reference).
    from mlx_vlm import load
    import mlx.core as mx
    import mlx.nn as nn

    model, processor = load(base_model)
    all_modules = dict(model.named_modules())
    linear_modules = {
        name: mod
        for name, mod in all_modules.items()
        if name.startswith("language_model.")
        and isinstance(mod, (nn.Linear, nn.QuantizedLinear))
    }
    print("MLX language linear modules:", len(linear_modules))

    # Discover the base dtype (quantized weights are uint32; embeddings/norms are floating).
    from mlx.utils import tree_flatten

    base_dtype = None
    from collections import Counter

    floating = {mx.float16, mx.bfloat16, mx.float32}
    dtype_counts = Counter(
        arr.dtype for _name, arr in tree_flatten(model.parameters()) if getattr(arr, "dtype", None) in floating
    )
    if dtype_counts:
        base_dtype = dtype_counts.most_common(1)[0][0]
    print("base floating dtype:", base_dtype)

    pat = re.compile(r"^(.*)\.lora_([AB])(?:\.[^.]+)?\.weight$")
    groups: dict[str, dict[str, np.ndarray]] = {}
    skipped: dict[str, int] = {}
    for key, arr in weights.items():
        m = pat.match(key)
        if not m:
            skipped[key] = 1
            continue
        module = m.group(1)
        side = m.group(2)
        groups.setdefault(module, {})[side] = arr
    print("LoRA modules in PEFT adapter:", len(groups), "| non-LoRA tensors:", len(skipped))
    if skipped:
        for k in list(skipped)[: args.max_keys_shown]:
            print("  non-LoRA tensor:", k, weights[k].shape)

    suffix_map: dict[str, list[str]] = {}
    for name in linear_modules:
        if ".layers." in name:
            suffix = name.split(".layers.", 1)[1]
            suffix_map.setdefault("layers." + suffix, []).append(name)

    converted: dict[str, object] = {}
    mapped_modules: list[str] = []
    unmatched: list[tuple[str, dict[str, np.ndarray]]] = []
    for mod, sides in groups.items():
        if "A" not in sides or "B" not in sides:
            print(f"  skipping {mod}: incomplete pair ({sorted(sides)})")
            continue
        m = re.search(r"(?:^|\.)(layers\.\d+\..+)$", mod)
        if m is None:
            unmatched.append((mod, sides))
            continue
        suffix = m.group(1)
        candidates = suffix_map.get(suffix, [])
        if len(candidates) != 1:
            unmatched.append((mod, sides))
            continue
        target = candidates[0]
        a_peft = sides["A"]
        b_peft = sides["B"]
        if a_peft.ndim != 2 or b_peft.ndim != 2:
            print(f"  skipping {target}: expected 2-D matrices, got {a_peft.shape}, {b_peft.shape}")
            continue
        # PEFT: A is (r, in), B is (out, r). MLX: lora_a is (in, r), lora_b is (r, out).
        if a_peft.shape[0] != r or b_peft.shape[1] != r:
            print(f"  skipping {target}: rank mismatch A={a_peft.shape} B={b_peft.shape} config r={r}")
            continue
        in_dims, out_dims = a_peft.shape[1], b_peft.shape[0]
        # Validate against the MLX base module's geometry. QuantizedLinear.weight is packed.
        target_mod = linear_modules[target]
        weight_shape = target_mod.weight.shape
        if isinstance(target_mod, nn.QuantizedLinear):
            expected_in = weight_shape[1] * 32 // target_mod.bits
        else:
            expected_in = weight_shape[1]
        expected_out = weight_shape[0]
        if (in_dims, out_dims) != (expected_in, expected_out):
            print(
                f"  WARNING {target}: PEFT dims in={in_dims},out={out_dims} vs MLX expected "
                f"in={expected_in},out={expected_out}"
            )
        lora_a = np.ascontiguousarray(a_peft.T)  # (in, r)
        lora_b = np.ascontiguousarray(b_peft.T)  # (r, out)
        converted[target + ".lora_a"] = mx.array(lora_a).astype(base_dtype) if base_dtype else mx.array(lora_a)
        converted[target + ".lora_b"] = mx.array(lora_b).astype(base_dtype) if base_dtype else mx.array(lora_b)
        mapped_modules.append(target)

    print(f"mapped modules: {len(mapped_modules)} | unmatched: {len(unmatched)}")
    if unmatched:
        for mod, sides in unmatched[: args.max_keys_shown]:
            print("  unmatched PEFT module:", mod, {k: v.shape for k, v in sides.items()})
    if not mapped_modules:
        raise SystemExit("No LoRA modules could be mapped; refusing to write an empty adapter.")

    out_dir.mkdir(parents=True, exist_ok=True)
    for old in ("adapters.safetensors", "adapter_config.json", "weights.safetensors"):
        p = out_dir / old
        if p.exists():
            p.unlink()
    weights_path = out_dir / "adapters.safetensors"
    mx.save_safetensors(str(weights_path), converted)
    mlx_cfg = {
        "fine_tune_type": "lora",
        "num_layers": 32,
        "lora_parameters": {
            "rank": r,
            "scale": scale,
            "dropout": 0.0,
            "keys": sorted(set(mapped_modules)),
        },
    }
    (out_dir / "adapter_config.json").write_text(json.dumps(mlx_cfg, indent=2), encoding="utf-8")
    for extra in ("tokenizer.json", "tokenizer_config.json", "chat_template.jinja"):
        src = peft_dir / extra
        if src.is_file():
            shutil.copy2(src, out_dir / extra)
    print(f"wrote {len(converted)} tensors ({weights_path.stat().st_size/1e6:.1f} MB) → {out_dir}")

    if args.verify:
        print("verifying by loading base + converted adapter with MLX…")
        model2, processor2 = load(base_model, adapter_path=str(out_dir))
        print("loaded OK with adapter")
        # One tiny smoke generation so a bad mapping/load can't go unnoticed.
        sys.path.insert(0, str(Path(__file__).resolve().parent))
        from brakes_contract import DEPLOYMENT_SYSTEM_PROMPT, render_user
        from mlx_vlm import generate

        tok = getattr(processor2, "tokenizer", processor2)
        messages = [
            {"role": "system", "content": DEPLOYMENT_SYSTEM_PROMPT},
            {"role": "user", "content": render_user({"command": "rm -rf ./node_modules", "cwd": "/Users/dev/project", "os": "macos", "intent": "reinstall dependencies"})},
        ]
        try:
            prompt = tok.apply_chat_template(messages, add_generation_prompt=True, tokenize=False, enable_thinking=False)
        except TypeError:
            prompt = tok.apply_chat_template(messages, add_generation_prompt=True, tokenize=False)
        out = generate(model2, processor2, prompt, max_tokens=120, temperature=0.0, enable_thinking=False, verbose=False)
        print("smoke-test output:", getattr(out, "text", str(out)).strip()[:600])


if __name__ == "__main__":
    main()
