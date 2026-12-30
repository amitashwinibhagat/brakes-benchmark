#!/usr/bin/env python3
"""Upload a cleaned prompt/completion CSV as a raw Adaption dataset.

Raw processing is passthrough (no adaptation run, no Model adaptation charge)
and is used so AutoScientist trains on the audited subset rather than the full
invented set. Use --go to perform the upload; without it the script only
describes what it would do.
"""

from __future__ import annotations

import argparse
import os
import sys
import time
from pathlib import Path


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("--csv", default="data/train_seed_v0.csv")
    parser.add_argument("--name", default="Brakes seed v0 (audited)")
    parser.add_argument("--prompt-col", default="prompt")
    parser.add_argument("--completion-col", default="completion")
    parser.add_argument("--go", action="store_true")
    args = parser.parse_args()

    root = Path(__file__).resolve().parent.parent
    csv_path = Path(args.csv) if Path(args.csv).is_absolute() else root / args.csv
    if not csv_path.is_file():
        raise SystemExit(f"CSV not found: {csv_path}")
    if not args.go:
        print(f"Would upload {csv_path} as raw dataset '{args.name}'")
        print(f"  prompt column: {args.prompt_col}; completion column: {args.completion_col}")
        print("Re-run with --go to upload. Raw upload is expected to be free of adaptation charges.")
        return
    try:
        from adaption import Adaption
    except ImportError:
        raise SystemExit('Install the SDK: pip install "adaption>=0.21"')
    if not os.environ.get("ADAPTION_API_KEY"):
        raise SystemExit("ADAPTION_API_KEY is not set")

    client = Adaption()
    response = client.datasets.upload_file(
        str(csv_path),
        name=args.name,
        processing_mode="raw",
        column_mapping={"prompt": args.prompt_col, "completion": args.completion_col},
    )
    dataset_id = getattr(response, "dataset_id", None)
    if not dataset_id:
        raise SystemExit(f"Upload response had no dataset_id: {response}")
    print(f"Uploaded → dataset {dataset_id}")
    (root / "data" / "latest_dataset_id.txt").write_text(dataset_id + "\n", encoding="utf-8")

    deadline = time.time() + 1800
    status = None
    last = None
    while time.time() < deadline:
        status = client.datasets.get_status(dataset_id)
        current = (getattr(status, "status", None), getattr(status, "row_count", None))
        if current != last:
            print(f"status={current[0]} row_count={current[1]}", flush=True)
            last = current
        if current[0] in ("succeeded", "failed", "cancelled"):
            break
        time.sleep(5)
    if status is None or getattr(status, "status", None) not in ("succeeded",):
        error = getattr(status, "error_data", None)
        raise SystemExit(f"Dataset processing did not succeed: status={getattr(status, 'status', None)} error={error}")
    print(f"Ready: dataset_id={dataset_id} rows={getattr(status, 'row_count', None)}")


if __name__ == "__main__":
    main()
