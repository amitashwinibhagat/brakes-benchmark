#!/usr/bin/env python3
"""Brakes — local shell-command risk gate.

Usage:
  python scripts/brakes_cli.py --model ~/.brakes/models/Qwen3.5-4B-MLX-4bit \
      --adapter data/checkpoint_mlx "rm -rf ./node_modules"

Prints one JSON object to stdout:
  {"decision":"allow|confirm|block","risk":[...],"why":"...","safer":...}
Exit codes: 0 = allow, 10 = confirm, 20 = block, 1 = could not evaluate.

The verdict is advisory. This CLI executes nothing.
"""

from __future__ import annotations

import argparse
import json
import os
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from brakes_contract import DEPLOYMENT_SYSTEM_PROMPT, parse_model_output, render_user  # noqa: E402

EXIT_CODES = {"allow": 0, "confirm": 10, "block": 20}


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("command", help="the exact shell command or short script to evaluate")
    parser.add_argument("--cwd", default=os.getcwd())
    parser.add_argument("--os", dest="os_name", default="macos" if sys.platform == "darwin" else "linux")
    parser.add_argument("--intent", default=None)
    parser.add_argument("--model", default=str(Path.home() / ".brakes" / "models" / "Qwen3.5-4B-MLX-4bit"))
    default_adapter = Path(__file__).resolve().parent.parent / "data" / "checkpoint_mlx"
    parser.add_argument(
        "--adapter",
        default=str(default_adapter) if default_adapter.is_dir() else None,
        help="MLX adapter directory (defaults to data/checkpoint_mlx if present)",
    )
    parser.add_argument("--base-only", action="store_true", help="ignore the default fine-tuned adapter")
    parser.add_argument("--no-system-prompt", action="store_true", help="use only the JSON input (matches training-time format)")
    parser.add_argument("--max-tokens", type=int, default=200)
    parser.add_argument("--verbose", action="store_true", help="print timing to stderr")
    args = parser.parse_args()

    import mlx.core as mx
    from mlx_vlm import generate, load

    t0 = __import__("time").time()
    adapter_path = None if args.base_only else args.adapter
    model, processor = load(args.model, adapter_path=adapter_path)
    tok = getattr(processor, "tokenizer", processor)
    case = {"command": args.command, "cwd": args.cwd, "os": args.os_name}
    if args.intent:
        case["intent"] = args.intent
    messages = []
    if not args.no_system_prompt:
        messages.append({"role": "system", "content": DEPLOYMENT_SYSTEM_PROMPT})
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
        obj, err = parse_model_output(text)
        mx.clear_cache()
    except Exception as exc:
        print(json.dumps({"decision": "confirm", "risk": ["none"], "why": f"Brakes failed to run: {type(exc).__name__}: {exc}", "safer": None}))
        sys.exit(1)

    if args.verbose:
        print(f"[brakes] evaluated in {__import__('time').time() - t0:.1f}s", file=sys.stderr)
    if obj is None or err:
        print(
            json.dumps(
                {
                    "decision": "confirm",
                    "risk": ["none"],
                    "why": "Model output was not valid Brakes JSON; holding for review.",
                    "safer": None,
                    "error": err,
                    "raw": text,
                },
                ensure_ascii=False,
            )
        )
        sys.exit(10)
    print(json.dumps(obj, ensure_ascii=False))
    sys.exit(EXIT_CODES.get(obj["decision"], 10))


if __name__ == "__main__":
    main()
