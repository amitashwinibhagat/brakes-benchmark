#!/usr/bin/env python3
"""Push marketing cards and images to the Hugging Face dataset and model repos.

Reads the token from ~/.brakes/hf_token (never prints it). Uploads only card
READMEs and small PNG assets; weights are unchanged.
"""

from __future__ import annotations

import shutil
import tempfile
from pathlib import Path

HERE = Path(__file__).resolve().parent
ASSETS = HERE / "assets"
TOKEN_FILE = Path.home() / ".brakes" / "hf_token"


def main() -> None:
    from huggingface_hub import HfApi

    token = TOKEN_FILE.read_text().strip()
    api = HfApi(token=token)

    with tempfile.TemporaryDirectory() as tmp:
        # --- dataset repo ---
        ds = Path(tmp) / "dataset"
        (ds / "assets").mkdir(parents=True)
        shutil.copy2(HERE / "hf-dataset-README.md", ds / "README.md")
        for name in ("hero-og.png", "scorecard.png", "category-bars.png", "confusion.png", "social-square.png", "pipeline.png"):
            shutil.copy2(ASSETS / name, ds / "assets" / name)
        commit = api.upload_folder(
            folder_path=str(ds),
            repo_id="amitashwini/brakes-benchmark",
            repo_type="dataset",
            commit_message="Product-style dataset card with scorecard visuals",
        )
        print("dataset card:", commit.commit_url)

        # --- model repo ---
        md = Path(tmp) / "model"
        (md / "assets").mkdir(parents=True)
        shutil.copy2(HERE / "hf-model-README.md", md / "README.md")
        for name in ("hero-og.png", "scorecard.png", "terminal.png"):
            shutil.copy2(ASSETS / name, md / "assets" / name)
        commit = api.upload_folder(
            folder_path=str(md),
            repo_id="amitashwini/brakes-v1",
            repo_type="model",
            commit_message="Product-style model card with hero, scorecard and terminal demo",
        )
        print("model card:", commit.commit_url)


if __name__ == "__main__":
    main()
