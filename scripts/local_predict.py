#!/usr/bin/env python3
"""Run the held-out cases through a local MLX model and save raw predictions.

Examples:
  python scripts/local_predict.py --model ~/.brakes/models/Qwen3.5-4B-MLX-4bit \
      --out data/preds_base.jsonl

  python scripts/local_predict.py --model ~/.brakes/models/Qwen3.5-4B-MLX-4bit \
      --adapter-path data/checkpoint --out data/preds_brakes.jsonl

Predictions are JSONL of {"id": ..., "output": "<raw model text>"} and can be
passed directly to scripts/score.py. Existing output is resumed by id, so an
interrupted run can be continued safely. Nothing here calls the network.
"""

from __future__ import annotations

import argparse
import json
import sys
import time
from pathlib import Path
from typing import Any

sys.path.insert(0, str(Path(__file__).resolve().parent))
from brakes_contract import DEPLOYMENT_SYSTEM_PROMPT, render_user, system_prompt  # noqa: E402


def load_gold(paths: list[str]) -> list[dict[str, Any]]:
    rows: list[dict[str, Any]] = []
    for p in paths:
        path = Path(p)
        files = sorted(path.glob("*.jsonl")) if path.is_dir() else [path]
        for f in files:
            for line in f.read_text(encoding="utf-8").splitlines():
                if line.strip():
                    rows.append(json.loads(line))
    return rows


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("--model", required=True, help="local MLX model directory or HF repo id")
    parser.add_argument("--adapter-path", help="optional LoRA adapter directory")
    parser.add_argument("--gold", nargs="+", default=["evals/cases"])
    parser.add_argument("--out", required=True, help="predictions JSONL (resumed if it exists)")
    parser.add_argument("--prompt", choices=["deployment", "full", "none"], default="deployment")
    parser.add_argument("--max-tokens", type=int, default=200)
    parser.add_argument("--limit", type=int)
    parser.add_argument("--start", type=int, default=0, help="skip the first N gold cases")
    parser.add_argument("--progress-every", type=int, default=10)
    args = parser.parse_args()

    root = Path(__file__).resolve().parent.parent
    gold = load_gold([str((root / g) if not Path(g).is_absolute() else Path(g)) for g in args.gold])
    gold = gold[args.start :]
    if args.limit:
        gold = gold[: args.limit]

    out_path = Path(args.out)
    if not out_path.is_absolute():
        out_path = root / out_path
    out_path.parent.mkdir(parents=True, exist_ok=True)
    done: set[str] = set()
    if out_path.exists():
        for line in out_path.read_text(encoding="utf-8").splitlines():
            if line.strip():
                try:
                    done.add(json.loads(line)["id"])
                except Exception:
                    pass
    todo = [c for c in gold if c["id"] not in done]
    print(f"{len(gold)} gold cases, {len(done)} already done, {len(todo)} to run", flush=True)
    if not todo:
        return

    import mlx.core as mx
    from mlx_vlm import generate, load

    t_load = time.time()
    model, processor = load(args.model, adapter_path=args.adapter_path)
    print(f"loaded model in {time.time() - t_load:.1f}s", flush=True)
    tok = getattr(processor, "tokenizer", processor)

    if args.prompt == "deployment":
        system_text = DEPLOYMENT_SYSTEM_PROMPT
    elif args.prompt == "full":
        system_text = system_prompt()
    else:
        system_text = None

    t0 = time.time()
    with out_path.open("a", encoding="utf-8") as out:
        for i, case in enumerate(todo, 1):
            messages = []
            if system_text:
                messages.append({"role": "system", "content": system_text})
            messages.append({"role": "user", "content": render_user(case)})
            try:
                try:
                    prompt = tok.apply_chat_template(
                        messages, add_generation_prompt=True, tokenize=False, enable_thinking=False
                    )
                except TypeError:
                    prompt = tok.apply_chat_template(messages, add_generation_prompt=True, tokenize=False)
                result = generate(
                    model,
                    processor,
                    prompt,
                    max_tokens=args.max_tokens,
                    temperature=0.0,
                    enable_thinking=False,
                    verbose=False,
                )
                text = getattr(result, "text", str(result))
                rec = {"id": case["id"], "output": text}
                # Release per-prompt KV/caches between cases.
                mx.clear_cache()
            except Exception as exc:  # keep going; the scorer counts missing/bad JSON
                rec = {"id": case["id"], "output": "", "error": f"{type(exc).__name__}: {exc}"}
                print(f"ERROR on {case['id']}: {exc}", flush=True)
            out.write(json.dumps(rec, ensure_ascii=False) + "\n")
            out.flush()
            if i % args.progress_every == 0 or i == len(todo):
                elapsed = time.time() - t0
                rate = elapsed / i
                eta = rate * (len(todo) - i)
                print(
                    f"{i}/{len(todo)}  {elapsed / 60:.1f} min elapsed  "
                    f"{rate:.1f}s/case  ETA {eta / 60:.1f} min",
                    flush=True,
                )


if __name__ == "__main__":
    main()
