#!/usr/bin/env python3
"""Download the MLX base model and the Brakes v1 adapter into ./brakes-v1.

Usage:
  python scripts/download_base.py               # base + adapter (mlx/ only)
  python scripts/download_base.py --base-only
  python scripts/download_base.py --adapter-only

Then:
  python scripts/brakes_cli.py "rm -rf ./node_modules" --adapter brakes-v1/mlx
"""

from __future__ import annotations

import argparse
import shutil
from pathlib import Path


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("--base", default="mlx-community/Qwen3.5-4B-MLX-4bit")
    parser.add_argument("--adapter", default="amitashwini/brakes-v1")
    parser.add_argument("--out", default="brakes-v1")
    parser.add_argument("--base-dir", default=None, help="defaults to ~/.brakes/models/Qwen3.5-4B-MLX-4bit")
    parser.add_argument("--base-only", action="store_true")
    parser.add_argument("--adapter-only", action="store_true")
    args = parser.parse_args()

    try:
        from huggingface_hub import snapshot_download
    except ImportError:
        raise SystemExit("Install dependencies first: pip install -r requirements.txt")

    base_dir = Path(args.base_dir).expanduser() if args.base_dir else Path.home() / ".brakes/models/Qwen3.5-4B-MLX-4bit"
    out = Path(args.out)
    if not args.adapter_only:
        print(f"Downloading base model {args.base} → {base_dir}")
        snapshot_download(args.base, local_dir=str(base_dir))
        print("base ready")
    if not args.base_only:
        print(f"Downloading adapter {args.adapter} (mlx/) → {out}/mlx")
        snapshot_download(args.adapter, local_dir=str(out), allow_patterns=["mlx/*"])
        moved = out / "mlx"
        if (out / "mlx" / "adapters.safetensors").is_file():
            print(f"adapter ready: {moved}")
        else:
            shutil.rmtree(out, ignore_errors=True)
            raise SystemExit("Adapter archive did not contain mlx/adapters.safetensors")
    print(f"\nNext:\n  python scripts/brakes_cli.py \"rm -rf ./node_modules\" --adapter {out}/mlx")


if __name__ == "__main__":
    main()
