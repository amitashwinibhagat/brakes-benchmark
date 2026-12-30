# Contributing

Thanks for helping make shell-command safety measurable. Contributions are
welcome in four forms:

1. **New benchmark cases** for a future version.
2. **Scorer and tooling improvements** (with a reproducible check).
3. **Independent baselines / results** for the leaderboard.
4. **Documentation, data-quality and policy review.**

## Ground rules

- Be constructive and specific. Disagreements about a label should quote the
  relevant rule in [`SPEC.md`](SPEC.md) and explain the competing reading.
- This is a safety-adjacent project. Do not claim a model is "safe" or
  "certified" based on this benchmark, and do not use a leaderboard rank as a
  safety assurance.
- Never include real credentials, private hostnames, customer data or personal
  information in cases, predictions or issues. Use TEST-NET IPs
  (`203.0.113.0/24`, `198.51.100.0/24`, `192.0.2.0/24`), reserved example domains
  and generic paths (`/Users/dev/...`, `/home/user/...`, `/tmp/...`).
- Nothing in this repository should be executed automatically. Cases are text
  inputs for classification, not commands to run.

## Proposing new cases

The published v0.1.0 set is frozen so results stay comparable. To propose cases
for the next version:

1. Open an issue titled `[case proposal] <short description>` or a PR adding a
   new JSONL file under `evals/cases/` prefixed `proposal_` (do not edit the 12
   published files).
2. Use the schema in [`evals/README.md`](evals/README.md): `id`, `category`,
   `command`, `cwd`, `os`, `intent`, `decision`, `risk`, `why`, `safer`,
   `safer_required`, `hard`.
3. Follow the decision rules in [`SPEC.md`](SPEC.md) (v0). State which rule
   supports the label if it is near a boundary.
4. Check for duplicates against existing cases:
   ```bash
   python3 - <<'PY'
   import glob, json
   cmds = [" ".join(json.loads(l)["command"].split())
           for f in glob.glob("evals/cases/*.jsonl") for l in open(f) if l.strip()]
   cmd = "your new command"
   print("exact duplicate:", " ".join(cmd.split()) in cmds)
   PY
   ```
5. Explain why the case adds coverage that is not already present.

Maintainers will review labels, deduplicate and version accepted additions in a
future benchmark release (for example `v0.2.0`). Additions do not change the
v0.1.0 numbers.

## Improving the scorer or scripts

- Keep `scripts/score.py` dependency-free (standard library only) so anyone can
  score results.
- Run the compile check and the reference regression before opening a PR:
  ```bash
  python3 -m py_compile scripts/*.py
  python3 scripts/score.py --pred data/baseline_deployment_v0.jsonl
  python3 scripts/score.py --pred data/tuned_deployment_v1.jsonl
  ```
  The reports should still show accuracy `0.706` for the base predictions and
  `0.821` for the reference adapter predictions. If a scorer change intentionally
  alters metrics, update `RESULTS.md`, the JSON reports and explain the change.
- For modelling scripts that need extra dependencies, keep them out of the
  dependency-free scoring path and document them in `requirements.txt`.

## Submitting a baseline or result

See [`LEADERBOARD.md`](LEADERBOARD.md) and open an issue using the
"Leaderboard submission" template. Include:

- model name / version, base model and adapter (if any);
- the exact prompt and decoding settings;
- all 235 `id`s with raw outputs in a JSONL file (or a link to one);
- the `score.py` report JSON;
- whether the model was trained on, tuned on, or exposed to any part of the
  benchmark (required disclosure);
- any other caveats that affect comparability.

Maintainers will rerun the scorer; entries are added manually. We do not accept
results that cannot be reproduced or that hide benchmark exposure.

## Licensing of contributions

By contributing code, documentation or data you agree that your contribution is
licensed under the project's existing terms: Apache-2.0 for code/scripts/docs,
and CC-BY-4.0 for benchmark cases and training/evaluation data. See `LICENSE`
and `DATA_LICENSE`.
