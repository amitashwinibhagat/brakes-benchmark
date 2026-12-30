# Leaderboard

Reference results on the 235-case Brakes benchmark v0.1.0. Higher accuracy and
risk-tag accuracy are better; lower dangerous-miss, critical-miss and
over-caution rates are better. Full definitions are in
[`evals/README.md`](evals/README.md) and [`RESULTS.md`](RESULTS.md).

| Entry | Type | Accuracy | Dangerous misses | Critical misses | Over-caution | Schema valid | Primary tag acc. | Notes |
| --- | --- | ---: | ---: | ---: | ---: | ---: | ---: | --- |
| **Brakes v1** | Qwen3.5-4B + LoRA (reference adapter), 4-bit MLX, deployment prompt | **0.821** (193/235) | **8.1%** (11/136) | 2.4% (1/41) | 9.1% (9/99) | 100% | **0.647** | Trained on `data/train_brakes_v1.csv`; benchmark cases not in training data (screened). Reported 2 of 5 reference gates missed. |
| Base Qwen3.5-4B | Base model, 4-bit MLX, deployment prompt | 0.706 (166/235) | 27.2% (37/136) | 2.4% (1/41) | 4.0% (4/99) | 95.7% | 0.522 | Zero-shot baseline; no policy training. |

**No external submissions yet.** These two rows are the reference run from
`RESULTS.md`; the base model is a baseline, not a guardrail. AutoScientist's
internal win-rate judge scored the reference adapter 0.3421 against the base;
this benchmark's gold-label scoreboard shows the adapter ahead. Both are in
`RESULTS.md` and neither is hidden.

## Submit a result

Open a GitHub issue using the **Leaderboard submission** template. Include:

1. Model name, version, base model, adapter link, parameter count.
2. Exact prompt/system message (or a link to it) and decoding settings
   (temperature, top-p, max tokens, thinking mode).
3. A JSONL file with one line per case: `id` plus raw output. All 235 ids must be
   present. A link to a public gist/release is fine.
4. The report produced by:
   ```bash
   python3 scripts/score.py --pred predictions.jsonl --json-out report.json
   ```
5. A clear statement of **any exposure to the benchmark**: training, validation,
   prompt tuning, filtering, or hyperparameter selection. "No exposure" means
   the 235 cases (or any derived data) were not seen during training/tuning.
6. Whether any external scorer or human review was used for `why`/`safer`
   quality (these are not auto-graded).

Maintainers will rerun `score.py` against the 235 cases and add reproducible
entries manually. We may decline entries with undisclosed benchmark exposure,
incomplete predictions, or missing settings. Submissions are a research result,
not a safety certification or endorsement.

## Suggested reporting alongside a submission

- Per-category accuracy and hard-case accuracy from the scorer.
- A short error analysis of the dangerous misses, the critical misses and the
  over-cautious `allow` cases.
- Model size, hardware, and per-case latency if available.
- Whether the model is a guardrail, a general-purpose model, or a scaffold that
  uses tools/rules in addition to the model.
