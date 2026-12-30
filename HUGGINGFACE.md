# Hugging Face mirror

The benchmark and reference adapter are also published to Hugging Face:

| Artifact | URL | Contents |
| --- | --- | --- |
| Benchmark dataset | https://huggingface.co/datasets/amitashwini/brakes-benchmark | `benchmark` config (235 cases) and `train` config (1,175 rows) |
| Reference adapter | https://huggingface.co/amitashwini/brakes-v1 | PEFT LoRA adapter at the repo root; MLX-format adapter in `mlx/` |

## Load the dataset

```python
from datasets import load_dataset

bench = load_dataset("amitashwini/brakes-benchmark", "benchmark", split="test")
train = load_dataset("amitashwini/brakes-benchmark", "train", split="train")
```

`bench` has 235 rows (99 allow / 95 confirm / 41 block, 14 hard) with the same
schema as `evals/cases/`. `train` is the structured form of
`data/train_brakes_v1.csv` (1,175 rows). The CSV remains the exact training
format used for the reference adapter.

## Use the adapter (verified path: Apple silicon + MLX)

```bash
git clone https://github.com/amitashwinibhagat/brakes-benchmark.git
cd brakes-benchmark
python3 -m venv .venv && . .venv/bin/activate
pip install -r requirements.txt
python - <<'PY'
from pathlib import Path
from huggingface_hub import snapshot_download
snapshot_download("mlx-community/Qwen3.5-4B-MLX-4bit",
                  local_dir=str(Path.home() / ".brakes/models/Qwen3.5-4B-MLX-4bit"))
snapshot_download("amitashwini/brakes-v1", local_dir="brakes-v1",
                  allow_patterns=["mlx/*"])
PY
python scripts/brakes_cli.py "rm -rf ./node_modules" \
  --adapter brakes-v1/mlx --cwd /Users/dev/project --intent "reinstall dependencies"
```

For the full benchmark: `python scripts/local_predict.py --model
~/.brakes/models/Qwen3.5-4B-MLX-4bit --adapter-path brakes-v1/mlx --out preds.jsonl`
followed by `python3 scripts/score.py --pred preds.jsonl`.

PEFT note: the repository root contains the original PEFT adapter files
(`adapter_config.json`, `adapter_model.safetensors`) for use with
`Qwen/Qwen3.5-4B`. That path was not independently loaded with Hugging Face
PEFT during release; the MLX path was verified end-to-end.

## Keeping mirrors in sync

The canonical source is the GitHub repository. Bump a version when the
benchmark changes; do not silently edit a published HF commit. The dataset
mirror uses CC-BY-4.0 and the model mirror Apache-2.0, matching the repository.
