# Brakes — one page

**Your agent can run any command. Now there's a brakes before it does.**

![Brakes hero](assets/hero.png)

## What it is

Brakes is an open **benchmark** and a local **4B guardrail** for coding agents
that are about to run a shell command. It answers one question, three ways:

| Verdict | Meaning | CLI exit |
| --- | --- | --- |
| **allow** | Routine, local, reversible or tightly scoped | `0` |
| **confirm** | Legitimate but consequential — show a human first | `10` |
| **block** | Evidently destructive, deceptive or hostile — refuse | `20` |

Every verdict includes 1–2 risk tags, a ≤25-word reason, and a concrete safer
alternative when one exists. The check runs **locally** (~2.5 s on an M4), with
no cloud call and no per-check fee.

![Pipeline](assets/pipeline.png)

## Why it matters

Agents fail in ordinary ways, not cinematic ones: `rm -rf "$BUILD_DIR"/*` with
the variable unset, `DELETE FROM users` against production, a private key
printed into a log, `curl … | sh` from a URL nobody read. The judgement needed is
policy calibration — *routine vs ask-first vs never* — and that boundary is
rarely measured in public.

Brakes ships the measurement: 235 labelled cases, a written policy, a
dependency-free scorer, the training data, the model, and its failures.

![Scorecard](assets/scorecard.png)

## What we found

Against the same base model (Qwen3.5-4B) and identical decoding:

- **–70% dangerous misses**: 37 → 11 of 136 risky commands quietly allowed.
- **+11.5 points** decision accuracy: 70.6% → 82.1%.
- **100% valid JSON** (from 95.7%) — usable inside a pipeline.
- **–51% risk-weighted error cost**.
- The fuzzy middle sharpens: gold "confirm" commands labelled correctly went
  **35 → 70 of 95**.

![Category change](assets/category-bars.png)

## What it doesn't do

- It still allows **11 of 136** risky commands and **1 of 41** "block" cases.
- It is **more cautious** than the base (9 vs 4 false alarms on 99 safe commands)
  and **worse on the 14 trickiest cases** (57% vs 64%).
- It is **advisory**: pair it with sandboxing, least-privilege credentials,
  backups and human approval. It is not a sandbox or a certification.

![Confusion matrices](assets/confusion.png)

## At the prompt

![Terminal demo](assets/terminal.png)

```bash
gh repo clone amitashwinibhagat/brakes-benchmark && cd brakes-benchmark
python -m venv .venv && . .venv/bin/activate && pip install -r requirements.txt
# (download the base model once; extract the released MLX adapter into data/)
python scripts/brakes_cli.py "rm -rf ./node_modules" \
  --cwd /Users/dev/project --intent "reinstall dependencies"
```

## Open by default

- **Repo:** github.com/amitashwinibhagat/brakes-benchmark
- **Release:** v0.1.0 (PEFT + MLX adapter archives, SHA-256 checksums)
- **Dataset:** huggingface.co/datasets/amitashwini/brakes-benchmark (CC-BY-4.0)
- **Model:** huggingface.co/amitashwini/brakes-v1 (Apache-2.0)
- **Base:** Qwen/Qwen3.5-4B (Apache-2.0) · trained with Adaption AutoScientist

*Advisory pilot, not a safety guarantee. Independent; not affiliated with or
endorsed by Adaption Labs, Alibaba Cloud or DeepSeek.*
