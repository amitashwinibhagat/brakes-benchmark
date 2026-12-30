#!/usr/bin/env python3
"""Recommend hyperparameters (free), then optionally launch an AutoScientist run.

Training has no documented estimate mode, so the script prints the free
recommendation first. `--go` launches only the configuration you specify and
caps the loop with `--max-iterations`; there is no way to undo a launched run,
so the script never launches by default.

Example (after the dataset is ready):
  python scripts/train_autoscientist.py --dataset-id <id> \
      --prompt-col original_prompt --completion-col original_completion \
      --model Qwen/Qwen3.5-4B \
      --max-iterations 2 --target-win-rate 0.85
  python scripts/train_autoscientist.py ... --go
"""

from __future__ import annotations

import argparse
import json
import os
import sys
import time
from pathlib import Path


def _credits(client) -> float | None:
    """Read the current balance using a free, non-launching estimate."""
    try:
        est = client.datasets.invent(
            rows=1,
            dataset_prompt="Credit balance probe only; do not create a dataset.",
            estimate=True,
        )
        return float(est.available_credits)
    except Exception:
        return None


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("--dataset-id", required=True)
    parser.add_argument("--model", default="Qwen/Qwen3.5-4B")
    # Raw uploaded files are exposed after ingestion as original_prompt /
    # original_completion (enhanced_* are null). For an Invent dataset use
    # enhanced_prompt / enhanced_completion instead.
    parser.add_argument("--prompt-col", default="original_prompt")
    parser.add_argument("--completion-col", default="original_completion")
    parser.add_argument("--max-iterations", type=int, default=2, choices=[1, 2, 3, 4, 5])
    parser.add_argument("--target-win-rate", type=float, default=0.85)
    parser.add_argument("--augmentation-domain-rows", type=float, default=0)
    parser.add_argument("--augmentation-general-rows", type=float, default=0)
    parser.add_argument("--idempotency-key", default="brakes-autoscientist-v0")
    parser.add_argument("--go", action="store_true")
    parser.add_argument("--recommend-only", action="store_true", help="print the free recommendation and exit")
    args = parser.parse_args()

    if not 0.5 < args.target_win_rate <= 1.0:
        raise SystemExit("--target-win-rate must be > 0.5 and <= 1.0")
    try:
        from adaption import Adaption
    except ImportError:
        raise SystemExit('Install the SDK: pip install "adaption>=0.21"')
    if not os.environ.get("ADAPTION_API_KEY"):
        raise SystemExit("ADAPTION_API_KEY is not set")
    client = Adaption()

    rec = client.autoscientist.recommend_hyperparams(
        dataset_id=args.dataset_id,
        model=args.model,
        augmentation_domain_rows=args.augmentation_domain_rows,
        augmentation_general_rows=args.augmentation_general_rows,
    )
    print("Free recommendation:")
    print("  model:", rec.model)
    print("  hyperparams:", json.dumps(rec.hyperparams.model_dump(exclude_none=True, mode="json"), indent=2))
    credits_before = _credits(client)
    if credits_before is not None:
        print(f"  credits before: {credits_before:.2f}")
    if args.recommend_only or not args.go:
        print("\nRecommendation only. Re-run with --go to launch training (this spends credits).")
        return

    kwargs = {
        "dataset_id": args.dataset_id,
        "model": args.model,
        "training_method": "instruction",
        "column_mapping": {"prompt": args.prompt_col, "completion": args.completion_col},
        "max_iterations": args.max_iterations,
        "target_win_rate": args.target_win_rate,
        "idempotency_key": args.idempotency_key,
    }
    if args.augmentation_domain_rows:
        kwargs["augmentation_domain_rows"] = args.augmentation_domain_rows
    if args.augmentation_general_rows:
        kwargs["augmentation_general_rows"] = args.augmentation_general_rows

    print("\nLaunching AutoScientist run…")
    run = client.autoscientist.create(**kwargs)
    run_data = run.model_dump(exclude_none=True, mode="json")
    print(json.dumps(run_data, indent=2, default=str))
    root = Path(__file__).resolve().parent.parent
    (root / "data" / "latest_run_id.txt").write_text(str(run.id) + "\n", encoding="utf-8")
    time.sleep(3)
    credits_after = _credits(client)
    if credits_after is not None and credits_before is not None:
        print(f"Credits after launch: {credits_after:.2f} (deducted {credits_before - credits_after:.2f})")


if __name__ == "__main__":
    main()
