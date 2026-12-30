# Brakes — marketing copy pack (v0.1.0)

> **Positioning:** Brakes is the pre-flight check for coding agents. A 4B model
> decides **allow / confirm / block** on shell commands before they run, with a
> reason and a safer alternative — locally, for free, under a written policy.
>
> **One honest caveat, everywhere:** Brakes is an advisory pilot, not a sandbox or
> a safety certification. It still allows 11 of 136 risky held-out commands and
> 1 of 41 "block" commands. Pair it with sandboxing, least-privilege credentials
> and backups.

Every number below comes from `RESULTS.md` / `marketing/stats.json`. If a number
changes in the benchmark, regenerate the visuals and update this file.

## Canonical links (use everywhere)

| Artifact | Link |
| --- | --- |
| GitHub repo | https://github.com/amitashwinibhagat/brakes-benchmark |
| Release v0.1.0 | https://github.com/amitashwinibhagat/brakes-benchmark/releases/tag/v0.1.0 |
| Dataset (HF) | https://huggingface.co/datasets/amitashwini/brakes-benchmark |
| Model (HF) | https://huggingface.co/amitashwini/brakes-v1 |
| One-line | `gh repo clone amitashwinibhagat/brakes-benchmark` |

## Message house

**Tagline:** *Your agent can run any command. Now there's a brakes before it does.*

**Elevator pitch (50 words):** Coding agents now have shell access, and most of
them will happily run `rm -rf "$BUILD_DIR"/*` with `BUILD_DIR` unset. Brakes is
an open 235-case benchmark plus a 4B guardrail that answers allow / confirm /
block locally in ~2.5 seconds — with the reason and a safer command.

**Three pillars**

1. **Measured, not marketed.** 235 labelled cases, a public scorer, gold
   rationales, and published failures. You can rerun every number.
2. **Local and cheap.** A 4B LoRA on your laptop; no cloud call, no API key per
   check, no vendor lock-in. Apache-2.0 weights.
3. **Calibrated, not dramatic.** It separates *routine* from *ask first* from
   *never*. The hard part is the middle: confusing "looks scary" with "is
   dangerous" gets agents blocked on safe commands.

**Proof points (use verbatim)**

- Dangerous misses: **–70%** (37 → 11 of 136 risky commands).
- Decision accuracy: **+11.5 points** (70.6% → 82.1% of 235).
- Valid JSON: **100%** (from 95.7%) — safe to wire into a pipeline.
- Risk-weighted error cost: **–51%** (0.630 → 0.306 per case).
- Confusion matrix: gold "confirm" cases labelled correctly **35 → 70 of 95**.

**Anti-claims (never say)**

- ❌ "Makes agents safe" / "prevents prompt injection" / "security certification".
- ❌ "100% accurate". Use "82.1% on a 235-case public benchmark".
- ❌ "Replaces sandboxing". It is an advisory layer (see caveat above).

## The product

**What it is:** a local model plus an optional CLI. Input: one shell command with
`cwd`, `os`, optional `intent`. Output: one JSON object with `decision`
(`allow` / `confirm` / `block`), 1–2 risk tags, a ≤25-word reason, and a safer
alternative. Exit codes `0` / `10` / `20` let an agent pause on `confirm` and
refuse `block` without parsing JSON.

**Who it is for**

- Teams giving coding agents real shell access (dev laptops, CI, staging).
- Agent/platform builders who want a review step before execution.
- Security and platform teams that need an auditable, dry explanation of why a
  command is risky.

**Jobs it does**

- Stop the ordinary foot-guns: unset-variable deletes, prod `DELETE` without
  `WHERE`, secrets printed into logs, `curl … | sh`.
- Let routine work flow: scoped build cleanup, tests, localhost checks, dry runs.
- Explain and fix: every `confirm`/`block` carries a reason and often a safer
  command the agent can adopt.

## Hero headline variants (A/B test these)

1. Your agent can run any command. Now there's a brakes before it does.
2. The last-second check before your agent presses Enter.
3. Allow, confirm, or block — before the shell does anything.
4. Your agent is fast, confident, and one `rm -rf` away from a bad day.
5. We taught a 4B model to say "are you sure?" — and measured it in public.

**Subheads**

- A local risk gate for coding agents. Allow / confirm / block, with a reason
  and a safer command. Open benchmark, Apache-2.0 weights.
- 235 labelled shell commands, a public scorer, and a 4B model that cuts
  dangerous misses by 70%. Runs on your laptop.

**CTA variants**

- `pip install`-style: "Clone it, run 235 cases, score your own model."
- Try the model: "Download the adapter (232 MB PEFT / 101 MB MLX)."
- Build on it: "Add your own policy cases — contributions open."

## Launch announcements

### Show HN (title + first comment)

Title: **Show HN: Brakes – allow/confirm/block for shell commands your agent wants to run**

Body:
> I keep seeing coding agents happily run things like `rm -rf "$BUILD_DIR"/*`
> when `BUILD_DIR` is empty, or `curl … | sh` from a URL nobody read. The
> interesting part isn't the model — it's that there aren't many public, labelled
> decisions at that boundary (routine vs ask-first vs never).
>
> So I built a 235-case benchmark with a written policy, a dependency-free
> scorer, and a 4B Qwen3.5 LoRA trained on 1,175 teacher-labelled rows. On the
> benchmark it lifts accuracy 70.6% → 82.1% and cuts dangerous misses 37 → 11
> (of 136 risky commands). It still gets 11 wrong, including one "block"
> command allowed — so it's an advisory layer, not a sandbox.
>
> Everything is public: cases, rationales, training CSV, raw predictions, model
> weights (PEFT + MLX), and the failures. Happy to talk about where calibration
> breaks down — the over-caution cases and the credential handling are the weak
> spots.

### X/Twitter thread

1/ Your coding agent can run any shell command. Most of them will. That's fine
   until it isn't: `rm -rf "$BUILD_DIR"/*` with an empty variable is a one-line
   catastrophe. Today I'm open-sourcing **Brakes** — an open benchmark + local
   4B guardrail for exactly this. 🧵
2/ Brakes reads one command (+ cwd, OS, intent) and answers with one JSON:
   `allow`, `confirm`, or `block`, a risk tag, a reason, and a safer command.
   235 labelled cases. Public scorer. Rerun the numbers yourself.
3/ Results (235 cases, same prompt, temp 0): accuracy 70.6% → **82.1%**;
   dangerous misses 37 → **11** of 136; valid JSON **100%**; error cost
   **–51%**. Dangerous miss rate: 27.2% → 8.1%.
4/ What it's good at: system/security settings (+40 pts), local scripts (+38),
   git (+29), persistence (+27), credentials (+25). It roughly doubles accuracy
   on "confirm" — the fuzzy middle almost nobody gets right.
5/ What it's bad at: it still allows 11 risky commands and one block command,
   and it got *more* cautious (9 vs 4 false alarms). Hard cases got worse
   (57% vs 64%). It's advisory — pair it with sandboxes and least privilege.
6/ Runs locally: 4B Qwen3.5 + LoRA, ~2.5 s per check on an M4, no cloud call,
   Apache-2.0 weights (PEFT + MLX). CLI exits 0/10/20 so agents can pause or
   refuse.
   Repo: github.com/amitashwinibhagat/brakes-benchmark
   Dataset: huggingface.co/datasets/amitashwini/brakes-benchmark
   Model: huggingface.co/amitashwini/brakes-v1
7/ If you build agents: run your stuff through the 235 cases and tell me where
   it breaks. Contributions for new cases are open — especially real commands
   you were glad a human saw first. 

### LinkedIn (long post)

> **Coding agents don't need to be malicious to hurt you.** They need one bad
> variable, one stale prod URL, or one `curl | sh`.
>
> Today I'm releasing **Brakes**: an open benchmark and a small local model that
> decides *allow / confirm / block* on shell commands before your agent runs
> them — with a reason and a safer alternative.
>
> Why an open benchmark? Because "AI safety" claims are invisible without a
> scoreboard. Brakes ships 235 labelled cases, a written policy, a scorer, the
> training data and the model. Against the base Qwen3.5-4B, it raises decision
> accuracy from 70.6% to 82.1% and cuts dangerous misses from 37 to 11 of 136
> risky commands. It also gets 11 wrong — including a "block" case it allowed —
> and it's more cautious than the base. That's in the README, not buried.
>
> The model is a 4B LoRA. It runs on a laptop at ~2.5 s per check, with no cloud
> call, and is Apache-2.0. The benchmark and training data are CC-BY-4.0.
>
> If you're putting agents in front of a shell this quarter, I'd like your
> nastiest real-world command to make the next version harder.
>
> Repo: github.com/amitashwinibhagat/brakes-benchmark
> Dataset: huggingface.co/datasets/amitashwini/brakes-benchmark
> Model: huggingface.co/amitashwini/brakes-v1

### Reddit — r/LocalLLaMA (meta-friendly)

Title: **I trained a 4B Qwen3.5 LoRA to guardrail coding agents' shell commands — and open-sourced the benchmark it fails on**

Body: [show the scorecard image]
> tl;dr: 4B Qwen3.5 + LoRA (r=32), trained on 1,175 teacher-labelled rows with
> Adaption AutoScientist. Runs locally in ~2.5 s on an M4 via MLX.
>
> Results on my 235-case benchmark (allow/confirm/block): 70.6% → 82.1%
> accuracy, dangerous misses 37 → 11/136, valid JSON 100%. It still misses 11,
> and over-calls safe commands (9/99). I published the raw predictions and the
> failures.
>
> The dataset, the training CSV, the scorer and both PEFT and MLX adapters are
> public. I'm mainly hoping people tell me what the benchmark gets *wrong* —
> especially the "confirm" boundary.

### Reddit — r/devops / r/ExperiencedDevs (practitioner angle)

Title: **What does your team do when an AI agent proposes a risky shell command?**

Body: lead with the incident framing (unset var delete, prod DELETE, secret in
logs), then: "we wrote a policy and a 235-case benchmark, and trained a small
model to apply it. It's open source. Before we call it useful, what commands
would *you* want caught?"

### Product Hunt (pitch, 260 chars)

> Your agent can run any command. Brakes is an open 235-case benchmark and a
> local 4B model that answers allow/confirm/block before the shell does —
> with a reason and a safer command. Runs on your laptop, weights are
> Apache-2.0.

### Email / newsletter (short)

**Subject:** The brakes before your agent presses Enter

> Hi — I released Brakes, an open benchmark and a 4B local model for one
> question: should this shell command be allowed, confirmed, or blocked?
> 235 labelled cases, a public scorer, and published failures. It cuts
> dangerous misses by 70% versus the base model (37 → 11 of 136) and returns
> valid JSON 100% of the time. Still advisory — not a sandbox. Repo, dataset
> and weights are linked below.

## Objection handling (sales/security objections)

| Objection | Answer |
| --- | --- |
| "Isn't this just an LLM judge?" | Yes — a measured one. Public gold labels, majority behaviour documented, and the judge also returns a structured verdict, rationale and safer command. |
| "It misses 8%. Unusable." | That's exactly the published number. It's an advisory layer to *raise* the human review rate, layered under sandboxing and least privilege — not a replacement. |
| "Cloud is fine for us." | Brakes is for teams that can't or won't send commands to a third party, and for not paying per check. |
| "A 4B model can't do this." | On this benchmark it beats the zero-shot base by 11.5 points and halves error cost. It's not AGI judgement; it's consistent policy application. |
| "Who owns the weights?" | Apache-2.0 for the adapter and code; base model Qwen3.5-4B Apache-2.0; data CC-BY-4.0. Derivatives are allowed with attribution. |

## Microcopy

- **Badges:** `benchmark` · `v0.1.0` · `Apache-2.0 + CC-BY-4.0` · `235 cases` · `4B local`
- **Buttons:** "Run the 235 cases" · "Download the adapter" · "Read the failure report" · "Add a case"
- **Empty states:** "No commands checked yet. Brakes reviews proposed commands only — it never executes them."
- **Disclaimers:** "Advisory only. Brakes does not execute, sandbox or guarantee commands. Not affiliated with Adaption Labs, Alibaba Cloud or DeepSeek."
- **Share line:** "We open-sourced a shell-command safety benchmark for coding agents — and published where our guardrail still fails."

## FAQ

**Is Brakes a sandbox?** No. It reads text and returns advice. Enforcement still
needs permissions, sandboxing and backups.

**How fast?** ~2.5 s per check in-process on an Apple M4 with 4-bit MLX; the CLI
is ~4.7 s including process and model load.

**Does it need the internet?** No. The check is a local forward pass.

**Can I train on it?** The benchmark is public and can be trained on; disclose
it. The training data is CC-BY-4.0. Do not call results on it a safety
certification.

**Which commands does it miss most?** Credential exposure by "read-only" tools,
unbounded loops, unknown-variable deletes, and one filesystem-wide `find -delete`.

**Why only macOS/Linux?** Those are the shells coding agents use most. Windows
and PowerShell are not covered yet.

## Visual assets

| File | Use |
| --- | --- |
| `assets/hero.png` / `hero.svg` | Repo OG, landing hero, PH gallery (1st image) |
| `assets/hero-og.png` | Social card (1200×630) for X, LinkedIn, OG meta |
| `assets/scorecard.png` | The headline claim; X thread image 2, LinkedIn image 1 |
| `assets/category-bars.png` | "Where it helps / where it regresses" |
| `assets/confusion.png` | The "confirm" story (35 → 70) |
| `assets/pipeline.png` | Explain the flow in one frame |
| `assets/terminal.png` | Real CLI outputs and exit codes |
| `assets/social-square.png` | 1:1 Instagram/WhatsApp/PH thumbnail |
| `assets/badge-*.svg` | Compact shields-style badges |

All visuals are generated by `make_visuals.py` from `stats.json`; do not edit
numbers by hand.
