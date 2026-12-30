# Brakes v0.1.0 — launch kit

The full copy pack lives in [`marketing/COPY_PACK.md`](marketing/COPY_PACK.md);
the one-page product summary is [`marketing/ONE_PAGER.md`](marketing/ONE_PAGER.md).
Visuals are in [`marketing/assets/`](marketing/assets) (regenerate with
`python marketing/make_visuals.py`).

## Canonical links

| Artifact | Link |
| --- | --- |
| GitHub repo | https://github.com/amitashwinibhagat/brakes-benchmark |
| Release v0.1.0 | https://github.com/amitashwinibhagat/brakes-benchmark/releases/tag/v0.1.0 |
| Dataset (CC-BY-4.0) | https://huggingface.co/datasets/amitashwini/brakes-benchmark |
| Model (Apache-2.0) | https://huggingface.co/amitashwini/brakes-v1 |

## The 30-second pitch

Coding agents now have shell access, and most of them will happily run
`rm -rf "$BUILD_DIR"/*` with `BUILD_DIR` unset. Brakes is an **open 235-case
benchmark** plus a **local 4B guardrail** that answers **allow / confirm / block**
in ~2.5 seconds — with the reason and a safer command. Against the base
Qwen3.5-4B it cuts dangerous misses by **70%** (37 → 11 of 136 risky commands),
raises accuracy to **82.1%**, and returns valid JSON **100%** of the time.
It still misses 11 and over-calls safe commands, so it is advisory — pair it with
sandboxing and least privilege.

## Launch assets

| Asset | File | Use |
| --- | --- | --- |
| Hero (16:9) | `marketing/assets/hero.png` / `.svg` | Repo header, landing, PH gallery |
| Social card (1200×630) | `marketing/assets/hero-og.png` | OG/Twitter meta, LinkedIn link preview |
| Square (1080×1080) | `marketing/assets/social-square.png` | Instagram/WhatsApp/PH thumbnail |
| Scorecard | `marketing/assets/scorecard.png` | The headline claim, X #2, LinkedIn #1 |
| Category bars | `marketing/assets/category-bars.png` | Where it helps / regresses |
| Confusion | `marketing/assets/confusion.png` | The "confirm" story (35 → 70) |
| Pipeline | `marketing/assets/pipeline.png` | Explains the flow |
| Terminal | `marketing/assets/terminal.png` | Real outputs + exit codes |
| Badges | `marketing/assets/badge-*.svg` | README, cards, posts |

## Suggested launch sequence

1. **Day 0 — publish quietly.** Repo, release, HF dataset and model are live.
   Fix anything surfaced by the first readers before amplifying.
2. **Day 1 — Show HN** (weekday morning US time). Use the title and first
   comment from `COPY_PACK.md`. Answer questions about failures first.
3. **Day 1 — X thread** with `hero-og.png`, `scorecard.png`, `confusion.png`.
4. **Day 2 — LinkedIn** long post with `scorecard.png`; tag no more than 3
   people who actually work on agent tooling.
5. **Day 2–3 — r/LocalLLaMA** (meta framing: base model, LoRA recipe, MLX
   speed) and **r/devops** (practitioner framing: "what does your team do when an
   agent proposes a risky command?").
6. **Week 1 — direct outreach** to 10–15 agent/platform teams with a one-paragraph
   ask: "run your agent's last 100 risky commands through the benchmark and tell
   me what it gets wrong."
7. **Ongoing** — accept new cases via PR; publish a v0.2 with a fresh hidden
   holdout before making stronger claims.

## Guardrails for the copy

- Never say "safe", "prevents prompt injection", "certified", or "100% accurate".
- Always pair the wins with: 11 of 136 missed, 1 of 41 block missed, more
  cautious than base, advisory only.
- Keep the disclaimer: not affiliated with or endorsed by Adaption Labs,
  Alibaba Cloud or DeepSeek; not a safety certification.
- Numbers come from `RESULTS.md`; regenerate visuals from `marketing/stats.json`.
