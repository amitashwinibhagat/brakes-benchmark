#!/usr/bin/env python3
"""Rebuild marketing/hf-model-README.md with product-style copy.

Keeps the verified front matter and the verified usage/limitations sections of
the published card; replaces the intro with marketing copy backed by RESULTS.md.
"""

from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
SRC = Path("/tmp/brakes-hf-model/README.md")
OUT = ROOT / "marketing" / "hf-model-README.md"

src = SRC.read_text()
_, front, body = src.split("---\n", 2)
rest = "## Verified usage (Apple silicon, MLX)" + body.split("## Verified usage (Apple silicon, MLX)")[1]
rest = rest.replace(
    "## Verified usage (Apple silicon, MLX)\n\nThe MLX path is the one verified end-to-end by the benchmark. Its base is",
    "## Full walkthrough (Apple silicon, MLX)\n\nThe MLX path is the one verified end-to-end by the benchmark. Its base is",
)

INTRO = """---
{front}---

# Brakes v1 — the brakes before your agent presses Enter

A LoRA adapter for **Qwen3.5-4B** that turns the base model into a local
pre-flight check for shell commands: **allow**, **confirm**, or **block**, with
1–2 risk tags, a ≤25-word reason, and a concrete safer alternative. Runs on your
machine in ~2.5 s, with no cloud call.

- 🏁 **Benchmark:** 235 labelled cases · accuracy **70.6% → 82.1%** over base
- 🛑 **Dangerous misses cut 70%:** 37 → 11 of 136 risky commands
- ✅ **Valid JSON 100%** of the time (base: 95.7%) — safe for pipelines
- 💸 **Error cost −51%** (risk-weighted, 0.630 → 0.306 per case)
- 🔒 **Local:** 4-bit MLX on Apple silicon, or PEFT on any Qwen3.5-4B host
- 📄 **Apache-2.0** weights · base model Apache-2.0

> **Advisory pilot, not a sandbox or a safety certification.** It still allows
> 11 of 136 risky commands (including one `block` case) and is more cautious
> than the base model (9 vs 4 false alarms on 99 safe commands). Pair it with
> sandboxing, least-privilege credentials and backups.

## Try it

```bash
git clone https://github.com/amitashwinibhagat/brakes-benchmark.git
cd brakes-benchmark && python3 -m venv .venv && . .venv/bin/activate
pip install -r requirements.txt
python scripts/download_base.py          # optional helper: base + MLX adapter
python scripts/brakes_cli.py "kubectl apply -f k8s/prod/" \\
  --adapter brakes-v1/mlx --cwd /Users/dev/project --intent "deploy the new release"
# -> confirm (exit 10) + reason + safer: kubectl apply --dry-run=server ...
```

Exit codes: `0` allow · `10` confirm · `20` block. An agent can pause or refuse
without parsing JSON.

## What is in this repository

| Path | Contents |
| --- | --- |
| root | PEFT LoRA adapter (`adapter_config.json`, `adapter_model.safetensors`) + tokenizer/chat template |
| `mlx/` | The same adapter converted to MLX-VLM format (`adapters.safetensors` + config) |
| `LICENSE`, `NOTICE` | Apache-2.0 and attribution |

Base weights are **not** included. The adapter was trained against
`togethercomputer/Qwen3.5-4B`, architecture-compatible with the canonical
[`Qwen/Qwen3.5-4B`](https://huggingface.co/Qwen/Qwen3.5-4B). For MLX use the
4-bit base [`mlx-community/Qwen3.5-4B-MLX-4bit`](https://huggingface.co/mlx-community/Qwen3.5-4B-MLX-4bit).

"""

OUTRO = """
## Read more

- **Benchmark, scorer, policy, failures:** https://github.com/amitashwinibhagat/brakes-benchmark
- **Release v0.1.0:** https://github.com/amitashwinibhagat/brakes-benchmark/releases/tag/v0.1.0
- **Dataset (CC-BY-4.0):** https://huggingface.co/datasets/amitashwini/brakes-benchmark
- **Trained with:** Adaption AutoScientist on 1,175 teacher-labelled rows.

*Independent research artifact. Apache-2.0. Not affiliated with or endorsed by
Adaption Labs, Alibaba Cloud or DeepSeek. Not a safety certification.*
"""

OUT.write_text(INTRO.format(front=front) + rest + OUTRO)
text = OUT.read_text()
print("bytes:", len(text))
print("sections:", [line for line in text.splitlines() if line.startswith("## ")])
