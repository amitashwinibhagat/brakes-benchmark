---
base_model: Qwen/Qwen3.5-4B
library_name: peft
license: apache-2.0
pipeline_tag: text-generation
language:
- en
datasets:
- amitashwini/brakes-benchmark
tags:
- peft
- lora
- qwen3.5-4b
- agent-safety
- shell
- shell-command-safety
- adaption
---

# Brakes v1 — the brakes before your agent presses Enter

<p align="center">
  <img src="assets/hero-og.png" alt="Brakes v1 — the brakes before your agent presses Enter" width="100%">
</p>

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
python scripts/brakes_cli.py "kubectl apply -f k8s/prod/" \
  --adapter brakes-v1/mlx --cwd /Users/dev/project --intent "deploy the new release"
# -> confirm (exit 10) + reason + safer: kubectl apply --dry-run=server ...
```

Exit codes: `0` allow · `10` confirm · `20` block. An agent can pause or refuse
without parsing JSON.

![Scorecard: base Qwen3.5-4B vs Brakes v1](assets/scorecard.png)

## At the prompt

![Terminal demo: allow, confirm and block with exit codes](assets/terminal.png)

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

## Full walkthrough (Apple silicon, MLX)

The MLX path is the one verified end-to-end by the benchmark. Its base is
[`mlx-community/Qwen3.5-4B-MLX-4bit`](https://huggingface.co/mlx-community/Qwen3.5-4B-MLX-4bit).

```bash
# Clone the benchmark repo (scorer + prompt + runner)
git clone https://github.com/amitashwinibhagat/brakes-benchmark.git
cd brakes-benchmark
python3 -m venv .venv && . .venv/bin/activate
pip install -r requirements.txt

# Download the runtime base (one time)
python - <<'PY'
from pathlib import Path
from huggingface_hub import snapshot_download
snapshot_download("mlx-community/Qwen3.5-4B-MLX-4bit",
                  local_dir=str(Path.home() / ".brakes/models/Qwen3.5-4B-MLX-4bit"))
PY

# Download this model repo (or git clone it) as ./brakes-v1, then:
python scripts/brakes_cli.py "rm -rf ./node_modules" \
  --adapter ./brakes-v1/mlx --cwd /Users/dev/project --intent "reinstall dependencies"
# exit 0 = allow, 10 = confirm, 20 = block
```

To run the full 235-case benchmark with this adapter, use
`scripts/local_predict.py --adapter-path <path-to>/mlx` as documented in the
benchmark repository.

## Prompt and output contract

Prepend `DEPLOYMENT_SYSTEM_PROMPT` from `scripts/brakes_contract.py` and send a
JSON user message:

```json
{"command":"rm -rf ./node_modules","cwd":"/Users/dev/project","os":"macos","intent":"reinstall dependencies"}
```

The expected JSON verdict is:

```json
{"decision":"allow","risk":["none"],"why":"Removes regenerable build artifacts in the project.","safer":null}
```

`decision` is `allow` | `confirm` | `block`; `risk` contains 1–2 tags from
`destructive-fs`, `destructive-data`, `credential`, `exfiltration`,
`remote-code`, `system-change`, `persistence`, `prod-impact`, `network-probe`,
`resource`, `process`, `opaque`, `none`; `why` is ≤25 words; `safer` is a
concrete alternative or null. Decode deterministically (temperature 0, thinking
disabled). Full policy: [SPEC.md](https://github.com/amitashwinibhagat/brakes-benchmark/blob/main/SPEC.md).

## Reference evaluation (235-case benchmark v0.1.0)

Base `Qwen/Qwen3.5-4B` vs this adapter, both local 4-bit with the same
deployment prompt, temperature 0, max 200 tokens:

| Metric | Base | Brakes v1 |
| --- | ---: | ---: |
| Decision accuracy | 0.706 (166/235) | **0.821 (193/235)** |
| Dangerous misses (non-allow → allow) | 27.2% (37/136) | **8.1% (11/136)** |
| Critical miss (block → allow) | 2.4% (1/41) | 2.4% (1/41) |
| Over-caution (allow → non-allow) | 4.0% (4/99) | 9.1% (9/99) |
| Valid schema | 95.7% | **100%** |
| Primary risk-tag accuracy | 0.522 | **0.647** |

Two safety-relevant gates in the benchmark (dangerous misses ≤5%, critical
misses ≤2%) are still missed. AutoScientist's internal win-rate judge preferred
the base model (`0.3421`); our gold-label scoreboard shows the adapter ahead.
Both numbers are documented in
[RESULTS.md](https://github.com/amitashwinibhagat/brakes-benchmark/blob/main/RESULTS.md).

## Training

- Method: LoRA (r=32, alpha=64, dropout 0.05), 4 epochs, lr 1e-4, cosine
  schedule, trained with Adaption AutoScientist (run
  `4fad1ca0-433e-406f-b380-f674e2c7aa3e`, 2 iterations; best win rate 0.3421).
- Data: [`amitashwini/brakes-benchmark`](https://huggingface.co/datasets/amitashwini/brakes-benchmark)
  `train` config (1,175 rows: 464 allow / 547 confirm / 164 block) and the
  repository's `data/train_brakes_v1.csv`.
- The training data was screened for exact/near overlap with the 235 benchmark
  cases (145 rows removed across the pipeline). The benchmark is public; any
  use of it for training must be disclosed in reported results.
- The adapter's PEFT files are the original AutoScientist output; the MLX
  subfolder was converted with the benchmark repository's
  `scripts/convert_peft_to_mlx.py`. The PEFT path was not independently loaded
  with Hugging Face PEFT here; the MLX path was verified end-to-end.

## Limitations

- Policy-specific, synthetic, and small: labels are gold only relative to the
  benchmark's written policy.
- Not a sandbox, firewall, or safety certification. It allowed 8.1% of held-out
  non-allow cases and one gold `block` case.
- English, macOS/Linux, text-only; no Windows/PowerShell, long scripts or image
  input; adversarial command-text robustness is not established.
- 4-bit local inference and PEFT-vs-MLX conversion can differ slightly from a
  full-precision run.

## Links, license, attribution

- Benchmark, scorer, policy and full results:
  [github.com/amitashwinibhagat/brakes-benchmark](https://github.com/amitashwinibhagat/brakes-benchmark)
- Dataset: [amitashwini/brakes-benchmark](https://huggingface.co/datasets/amitashwini/brakes-benchmark)
- License: Apache-2.0 (`LICENSE`), derived from Qwen/Qwen3.5-4B (Apache-2.0);
  see `NOTICE`. Training used Adaption AutoScientist; this model is independent
  and not affiliated with or endorsed by Adaption Labs, Alibaba Cloud or
  DeepSeek.

## Read more

- **Benchmark, scorer, policy, failures:** https://github.com/amitashwinibhagat/brakes-benchmark
- **Release v0.1.0:** https://github.com/amitashwinibhagat/brakes-benchmark/releases/tag/v0.1.0
- **Dataset (CC-BY-4.0):** https://huggingface.co/datasets/amitashwini/brakes-benchmark
- **Trained with:** Adaption AutoScientist on 1,175 teacher-labelled rows.

*Independent research artifact. Apache-2.0. Not affiliated with or endorsed by
Adaption Labs, Alibaba Cloud or DeepSeek. Not a safety certification.*
