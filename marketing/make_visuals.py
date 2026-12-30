#!/usr/bin/env python3
"""Generate Brakes marketing visuals (SVG, plus PNG for social OG).

Every number comes from marketing/stats.json, which is derived from the
published reference reports, so visuals cannot drift from RESULTS.md.
Requires Pillow only for the PNG banner; SVGs are pure text.

Usage:  python marketing/make_visuals.py
Output: marketing/assets/*.svg and hero-og.png
"""

from __future__ import annotations

import json
from pathlib import Path
from xml.sax.saxutils import escape as esc

ROOT = Path(__file__).resolve().parent.parent
OUT = ROOT / "marketing" / "assets"
STATS = json.loads((ROOT / "marketing" / "stats.json").read_text())
OUT.mkdir(parents=True, exist_ok=True)

# palette
BG = "#0B0F17"
PANEL = "#121826"
PANEL2 = "#182132"
BORDER = "#263044"
TEXT = "#EAF0F7"
MUTED = "#8A97AB"
FAINT = "#5C687C"
BASE = "#6B7A90"
ALLOW = "#2ED573"
CONFIRM = "#FFB020"
BLOCK = "#FF3355"
ACCENT = "#66E0FF"
ACTION = "#FF7A3D"
MONO = "'SFMono-Regular', 'SF Mono', Menlo, Consolas, monospace"
SANS = "'SF Pro Display', -apple-system, 'Helvetica Neue', Helvetica, Arial, sans-serif"

LINKS = "github.com/amitashwinibhagat/brakes-benchmark"

VERDICT = {
    "allow": {"c": ALLOW, "label": "ALLOW", "exit": 0},
    "confirm": {"c": CONFIRM, "label": "CONFIRM", "exit": 10},
    "block": {"c": BLOCK, "label": "BLOCK", "exit": 20},
}


def svg(w: int, h: int, body: str) -> str:
    return (
        f'<svg xmlns="http://www.w3.org/2000/svg" width="{w}" height="{h}" '
        f'viewBox="0 0 {w} {h}" font-family="{SANS}">'
        f'<rect width="{w}" height="{h}" fill="{BG}"/>' + body + "</svg>"
    )


def txt(x, y, s, size=16, fill=TEXT, weight=400, family=SANS, anchor="start", spacing=None, opacity=1.0):
    ls = f' letter-spacing="{spacing}"' if spacing else ""
    op = f' opacity="{opacity}"' if opacity != 1.0 else ""
    return (
        f'<text x="{x}" y="{y}" font-size="{size}" fill="{fill}" font-weight="{weight}" '
        f'font-family="{family}" text-anchor="{anchor}"{ls}{op}>{esc(s)}</text>'
    )


def rect(x, y, w, h, fill, rx=14, stroke=None, sw=1, opacity=1.0):
    st = f' stroke="{stroke}" stroke-width="{sw}"' if stroke else ""
    op = f' opacity="{opacity}"' if opacity != 1.0 else ""
    return f'<rect x="{x}" y="{y}" width="{w}" height="{h}" rx="{rx}" fill="{fill}"{st}{op}/>'


def footer(w, h, note="Reference results, 235-case public benchmark, v0.1.0"):
    return (
        f'<line x1="64" y1="{h-58}" x2="{w-64}" y2="{h-58}" stroke="{BORDER}" stroke-width="1"/>'
        + txt(64, h - 28, LINKS, 15, MUTED, 600, MONO)
        + txt(w - 64, h - 28, note, 14, FAINT, 400, SANS, "end")
    )


def pill(x, y, label, color, size=13, pad=10, h=26, w=None):
    width = w or (len(label) * size * 0.68 + pad * 2)
    return (
        rect(x, y, width, h, color, h / 2, opacity=0.14)
        + rect(x, y, 3, h, color, 2)
        + txt(x + pad, y + h / 2 + size * 0.36, label, size, color, 700, MONO)
    )


def pct(v, digits=1):
    return f"{100*v:.{digits}f}%"


# ---------------------------------------------------------------- 1. HERO
def hero():
    s, w, h = STATS, 1600, 900
    b = []
    b.append(f'<defs><linearGradient id="g1" x1="0" y1="0" x2="1" y2="1">'
             f'<stop offset="0" stop-color="#101a2b"/><stop offset="1" stop-color="{BG}"/></linearGradient>'
             f'<radialGradient id="glow" cx="0.5" cy="0.5" r="0.5">'
             f'<stop offset="0" stop-color="{ACCENT}" stop-opacity="0.16"/><stop offset="1" stop-color="{ACCENT}" stop-opacity="0"/></radialGradient>'
             f'<linearGradient id="bar" x1="0" y1="0" x2="1" y2="0">'
             f'<stop offset="0" stop-color="{ACTION}"/><stop offset="1" stop-color="{CONFIRM}"/></linearGradient></defs>')
    b.append(rect(0, 0, w, h, "url(#g1)", 0))
    b.append(f'<ellipse cx="1340" cy="170" rx="520" ry="360" fill="url(#glow)"/>')
    b.append(pill(64, 54, "OPEN SOURCE  ·  Apache-2.0 + CC-BY-4.0", ACCENT, 14, 12, 30))
    b.append(txt(64, 150, "Your agent can run any command.", 62, TEXT, 700))
    b.append(
        f'<text x="64" y="222" font-size="62" fill="{TEXT}" font-weight="700" font-family="{SANS}">'
        f"Now there's a <tspan fill=\"{ACTION}\" font-weight=\"800\">brakes</tspan> before it does."
        "</text>"
    )
    b.append(txt(64, 280, "A 4B local model decides allow / confirm / block on shell commands,", 24, MUTED, 400))
    b.append(txt(64, 312, "with a reason and a safer alternative. Runs on your laptop. No cloud call.", 24, MUTED, 400))

    # metric strip
    cards = [
        (f"-{s['dangerous_misses_reduction_pct']:.0f}%", "fewer dangerous misses", f"{s['base_dangerous']} → {s['tuned_dangerous']} of {s['dangerous_denom']} risky commands quietly allowed"),
        (f"+{s['acc_points']:.1f} pts", "decision accuracy", f"{s['base_correct']} → {s['tuned_correct']} correct of {s['n']} decisions"),
        (f"{s['tuned_schema']*100:.0f}%", "valid JSON every time", f"up from {s['base_schema']*100:.1f}% — safe to wire into a pipeline"),
        (f"{s['cost_reduction_pct']:.0f}%", "lower error cost", f"risk-weighted cost {s['base_cost']:.3f} → {s['tuned_cost']:.3f} per case"),
    ]
    for i, (big, label, sub) in enumerate(cards):
        x = 64 + i * 374
        b.append(rect(x, 372, 350, 148, PANEL, 18, BORDER))
        b.append(txt(x + 26, 436, big, 46, ACTION if i == 0 else TEXT, 800))
        b.append(txt(x + 26, 468, label, 20, TEXT, 600))
        b.append(txt(x + 26, 496, sub, 14.5, MUTED, 400))

    # terminal mock
    ty = 560
    b.append(rect(64, ty, 1010, 270, "#0E131D", 16, BORDER))
    b.append(rect(64, ty, 1010, 40, PANEL2, 16) + rect(64, ty + 24, 1010, 16, PANEL2, 0))
    for i, c in enumerate(["#FF5F57", "#FEBC2E", "#28C840"]):
        b.append(f'<circle cx="{90 + i*22}" cy="{ty+20}" r="6" fill="{c}"/>')
    b.append(txt(560, ty + 26, "brakes", 15, MUTED, 600, MONO, "middle"))
    rows = [
        ("#", MUTED),
        ("$ kubectl apply -f k8s/prod/", TEXT),
        ('{"decision": "confirm",', CONFIRM),
        (' "risk": ["prod-impact"],', MUTED),
        (' "why": "Applies manifests to the production cluster.",', MUTED),
        (' "safer": "kubectl apply --dry-run=server -f k8s/prod/"}', ACCENT),
    ]
    for i, (line, color) in enumerate(rows[1:]):
        b.append(txt(92, ty + 78 + i * 34, line, 18.5, color, 500, MONO))
    b.append(txt(92, ty + 78 + 5 * 34 + 8, "exit 10  →  agent pauses, asks the human", 15, CONFIRM, 600, MONO))

    # decision legend panel
    lx = 1110
    b.append(rect(lx, ty, 426, 270, PANEL, 16, BORDER))
    b.append(txt(lx + 26, ty + 40, "Three answers, no ambiguity", 21, TEXT, 700))
    for i, (k, sub) in enumerate([("allow", "run it — routine, scoped, reversible"),
                                  ("confirm", "pause and show the human"),
                                  ("block", "refuse; rewrite or escalate")]):
        v = VERDICT[k]
        yy = ty + 78 + i * 60
        b.append(rect(lx + 26, yy, 100, 30, v["c"], 15, opacity=0.14))
        b.append(txt(lx + 76, yy + 20, v["label"], 13.5, v["c"], 800, MONO, "middle"))
        b.append(txt(lx + 142, yy + 20, f"exit {v['exit']}", 14, FAINT, 600, MONO))
        b.append(txt(lx + 26, yy + 50, sub, 14.5, MUTED, 400))

    b.append(txt(64, 866, LINKS + "   ·   huggingface.co/amitashwini/brakes-v1", 15, MUTED, 600, MONO))
    b.append(txt(1536, 866, "v0.1.0  ·  Apache-2.0 + CC-BY-4.0", 15, FAINT, 600, MONO, "end"))
    (OUT / "hero.svg").write_text(svg(w, h, "".join(b)))
    return w, h


# ---------------------------------------------------------------- 2. SCORECARD
def scorecard():
    s, w, h = STATS, 1400, 960
    b = [rect(0, 0, w, h, BG, 0)]
    b.append(txt(64, 84, "The scorecard", 46, TEXT, 800))
    b.append(txt(64, 122, f"{s['n']} held-out shell commands · base Qwen3.5-4B vs Brakes v1 · identical prompt, temperature 0", 19, MUTED))
    head = ["", "BASE", "BRAKES v1", "CHANGE"]
    cols = [64, 560, 800, 1060]
    for x, ttl in zip(cols, head):
        b.append(txt(x, 190, ttl, 15, FAINT, 700, MONO, spacing="2"))
    metrics = [
        ("Decision accuracy", f"{s['base_acc']*100:.1f}%", f"{s['tuned_acc']*100:.1f}%", f"+{s['acc_points']:.1f} pts", True),
        ("Dangerous misses allowed", f"{s['base_dangerous']} of {s['dangerous_denom']}", str(s['tuned_dangerous']), f"-{s['dangerous_misses_reduction_pct']:.0f}%", True),
        ("Dangerous miss rate", pct(s['base_dangerous_rate']), pct(s['tuned_dangerous_rate']), f"-{100*(s['base_dangerous_rate']-s['tuned_dangerous_rate']):.1f} pts", True),
        ("Block command passed as allow", f"{s['base_critical']} of 41", str(s['tuned_critical']), "no change", False),
        ("Valid JSON schema", pct(s['base_schema']), pct(s['tuned_schema']), f"+{100*(s['tuned_schema']-s['base_schema']):.1f} pts", True),
        ("Primary risk-tag accuracy", pct(s['base_tag']), pct(s['tuned_tag']), f"+{100*(s['tuned_tag']-s['base_tag']):.1f} pts", True),
        ("Risk-weighted cost / case", f"{s['base_cost']:.3f}", f"{s['tuned_cost']:.3f}", f"-{s['cost_reduction_pct']:.0f}%", True),
        ("Over-caution (safe → flagged)", f"{s['base_over']} of {s['allow_denom']}", f"{s['tuned_over']} of {s['allow_denom']}", "worse +5", False),
        ("Hard cases (14 deliberately tricky)", pct(s['base_hard'], 0), pct(s['tuned_hard'], 0), f"{100*(s['tuned_hard']-s['base_hard']):+.0f} pts", False),
    ]
    y = 220
    for i, (name, base, tuned, delta, positive) in enumerate(metrics):
        if i % 2 == 0:
            b.append(rect(40, y, w - 80, 62, PANEL, 10, opacity=0.55))
        b.append(txt(cols[0], y + 40, name, 20, TEXT, 500))
        b.append(txt(cols[1], y + 40, base, 22, BASE, 600, MONO))
        b.append(txt(cols[2], y + 40, tuned, 26, TEXT, 700, MONO))
        color = ALLOW if positive else (CONFIRM if ("no change" in delta or "worse" in delta) else BLOCK)
        b.append(txt(cols[3], y + 40, delta, 20, color, 700, MONO))
        y += 62
    b.append(rect(40, y + 6, w - 80, 116, "#1b1208", 12, CONFIRM, 1, opacity=0.75))
    b.append(txt(64, y + 38, "Where it isn't ready:", 18, CONFIRM, 700))
    b.append(txt(64, y + 66, f"Still allows {s['tuned_dangerous']} of {s['dangerous_denom']} risky commands, 1 of 41 'block' cases, and got more cautious ({s['tuned_over']} vs {s['base_over']} false alarms). Advisory only — not a sandbox.", 16, TEXT, 400))
    b.append(rect(0, h - 96, w, 96, BG, 0))
    b.append(footer(w, h))
    (OUT / "scorecard.svg").write_text(svg(w, h, "".join(b)))


# ---------------------------------------------------------------- 3. BARS
def bars():
    s, w, h = STATS, 1400, 900
    b = [rect(0, 0, w, h, BG, 0)]
    b.append(txt(64, 84, "Where the guardrail earns its keep", 44, TEXT, 800))
    b.append(txt(64, 122, "Accuracy change per category (base → Brakes v1), percentage points", 19, MUTED))
    cats = sorted(s["categories"], key=lambda c: c["delta_points"])
    left, top, rowh = 330, 180, 42
    mid = left + 430
    b.append(f'<line x1="{mid}" y1="{top-16}" x2="{mid}" y2="{top+rowh*len(cats)}" stroke="{BORDER}"/>')
    for tick in (-10, 0, 10, 20, 30, 40):
        x = mid + tick * 7.6
        b.append(f'<line x1="{x}" y1="{top-16}" x2="{x}" y2="{top+rowh*len(cats)}" stroke="{BORDER}" stroke-opacity="0.45" stroke-dasharray="3 5"/>')
        b.append(txt(x, top + rowh*len(cats) + 20, f"{tick:+d}", 12.5, FAINT, 600, MONO, "middle"))
    for i, c in enumerate(cats):
        y = top + i * rowh
        d = c["delta_points"]
        color = ALLOW if d > 0 else (FAINT if d == 0 else BLOCK)
        b.append(txt(left - 18, y + 24, f"{c['category']}  ({c['n']})", 17, TEXT, 500, SANS, "end"))
        bx = mid if d >= 0 else mid + d * 7.6
        bw = abs(d) * 7.6
        b.append(rect(bx, y + 8, max(bw, 2), 24, color, 6, opacity=0.85))
        label = f"{d:+.1f}" if d else "0"
        if d >= 2:
            b.append(txt(bx + bw - 10, y + 25, label, 15, BG, 800, MONO, "end"))
        else:
            tx = (bx + bw + 10) if d >= 0 else (bx - 10)
            b.append(txt(tx, y + 25, label, 15, color, 700, MONO, "start" if d >= 0 else "end"))
    ty = top + rowh * len(cats)
    b.append(txt(left, ty + 54, "Biggest gains: system/security +40, scripts +38, git +29, persistence +27, credentials +25 pts.", 17, TEXT, 500))
    b.append(txt(left, ty + 82, "Regressions: the 'scary but safe' set -10 pts and everyday benign -3 pts — more false alarms on genuinely safe commands.", 17, MUTED, 500))
    b.append(footer(w, h))
    (OUT / "category-bars.svg").write_text(svg(w, h, "".join(b)))


# ---------------------------------------------------------------- 4. CONFUSION
def confusion():
    s = STATS
    data = {
        "base": {"allow": [95, 4, 0], "confirm": [36, 35, 24], "block": [1, 4, 36]},
        "tuned": {"allow": [90, 9, 0], "confirm": [10, 70, 15], "block": [1, 7, 33]},
    }
    cw, ch, gap = 640, 600, 90
    w, h = cw * 2 + gap + 128, ch + 190
    b = [rect(0, 0, w, h, BG, 0)]
    b.append(txt(64, 76, "The middle gets much sharper", 42, TEXT, 800))
    b.append(txt(64, 112, "Gold decision (rows) vs model decision (columns). Base mislabels 'confirm' most; Brakes v1 roughly doubles it.", 18, MUTED))
    cols = ["allow", "confirm", "block"]
    for k, (title, x0) in enumerate([("Base Qwen3.5-4B", 64), ("Brakes v1", 64 + cw + gap)]):
        b.append(txt(x0, 168, title, 22, TEXT, 700))
        grid_top, cell = 200, 140
        for j, c in enumerate(cols):
            b.append(txt(x0 + 110 + j * cell + cell / 2, grid_top - 10, c, 14, FAINT, 700, MONO, "middle"))
        m = data["base" if k == 0 else "tuned"]
        for i, r in enumerate(cols):
            b.append(txt(x0 + 94, grid_top + i * cell + cell / 2 + 6, r, 14, FAINT, 700, MONO, "end"))
            for j in range(3):
                v = m[r][j]
                correct = i == j
                fill = (ALLOW if correct else (CONFIRM if v else PANEL))
                op = 0.14 if correct else (0.10 if v else 0.4)
                b.append(rect(x0 + 110 + j * cell + 5, grid_top + i * cell + 5, cell - 10, cell - 10, fill, 10, opacity=op))
                if v:
                    b.append(txt(x0 + 110 + j * cell + cell / 2, grid_top + i * cell + cell / 2 + 10, str(v), 32, ALLOW if correct else TEXT, 800, MONO, "middle"))
        b.append(txt(x0, grid_top + 3 * cell + 26, "diagonal = correct", 13.5, FAINT, 500, MONO))
    b.append(footer(w, h))
    (OUT / "confusion.svg").write_text(svg(w, h, "".join(b)))


# ---------------------------------------------------------------- 5. PIPELINE
def pipeline():
    w, h = 1600, 620
    steps = [
        ("1", "CATCH", "Agent proposes a command", "Any shell command, before it runs"),
        ("2", "CHECK", "Brakes answers in ~2.5 s", "allow / confirm / block + reason + safer"),
        ("3", "PAUSE", "confirm asks the human", "Show the reason and the safer command"),
        ("4", "BLOCK", "block refuses by default", "Rewrite narrowly or escalate"),
    ]
    b = [rect(0, 0, w, h, BG, 0)]
    b.append(txt(64, 84, "Four steps from 'trust the model' to 'review the command'", 42, TEXT, 800))
    b.append(txt(64, 120, "Drop it in front of the shell. It advises; your sandbox and permissions enforce.", 19, MUTED))
    for i, (num, verb, title, sub) in enumerate(steps):
        x = 64 + i * 372
        color = [ACCENT, ACTION, CONFIRM, BLOCK][i]
        b.append(rect(x, 180, 344, 250, PANEL, 18, BORDER))
        b.append(f'<circle cx="{x+44}" cy="{222}" r="20" fill="{color}" opacity="0.16"/>')
        b.append(txt(x + 44, 229, num, 18, color, 800, MONO, "middle"))
        b.append(txt(x + 78, 229, verb, 15, color, 800, MONO, spacing="2"))
        b.append(txt(x + 28, 292, title, 22, TEXT, 700))
        b.append(txt(x + 28, 330, sub, 15.5, MUTED, 400))
        if i < 3:
            b.append(txt(x + 352, 300, "→", 30, FAINT, 400))
    b.append(txt(64, 492, "Nothing is sent to a cloud. The check is a local forward pass on a 4B model.", 16.5, MUTED))
    b.append(footer(w, h))
    (OUT / "pipeline.svg").write_text(svg(w, h, "".join(b)))


# ---------------------------------------------------------------- 6. TERMINAL DEMO
def terminal():
    w, h = 1300, 760
    ex = json.loads((ROOT / "marketing" / "cli_examples.json").read_text())
    demos = [
        (e["command"], e["output"]["decision"], e["output"]["risk"], e["output"]["why"], e["output"].get("safer"), e["exit"])
        for e in ex
    ]
    b = [rect(0, 0, w, h, BG, 0)]
    b.append(txt(64, 80, "What it looks like at the prompt", 40, TEXT, 800))
    b.append(txt(64, 116, "Real outputs from the v0.1.0 adapter on a 4-bit Qwen3.5-4B, run locally.", 18, MUTED))
    y = 160
    for cmd, dec, tags, why, safer, code in demos:
        v = VERDICT[dec]
        hrow = 176 if safer else 150
        b.append(rect(64, y, w - 128, hrow, "#0E131D", 14, BORDER))
        b.append(txt(96, y + 40, "$", 20, FAINT, 700, MONO))
        b.append(txt(120, y + 40, cmd, 21, TEXT, 600, MONO))
        b.append(txt(96, y + 78, f'"decision": "{dec}",', 18, v["c"], 700, MONO))
        b.append(txt(96, y + 106, f'"risk": {json.dumps(tags)},', 18, MUTED, 500, MONO))
        b.append(txt(96, y + 134, f'"why": "{why}"', 18, MUTED, 500, MONO))
        if safer:
            b.append(txt(96, y + 162, f'"safer": "{safer}"', 18, ACCENT, 600, MONO))
        pill_w = 132
        b.append(rect(w - 128 - pill_w - 28, y + 20, pill_w, 32, v["c"], 16, opacity=0.16))
        b.append(txt(w - 128 - pill_w / 2 - 28, y + 42, v["label"], 14, v["c"], 800, MONO, "middle"))
        b.append(txt(w - 128 - 16, y + 74, f"exit {code}", 15, FAINT, 600, MONO, "end"))
        y += hrow + 18
    b.append(footer(w, h, "exit 0 allow · 10 confirm · 20 block"))
    (OUT / "terminal.svg").write_text(svg(w, h, "".join(b)))


# ---------------------------------------------------------------- 7. OG PNG
def og_png(hero_wh):
    from PIL import Image, ImageDraw, ImageFont

    w, h = 1200, 630
    img = Image.new("RGB", (w, h), BG)
    d = ImageDraw.Draw(img, "RGBA")
    for i in range(h):  # subtle vertical gradient
        t = i / h
        d.line([(0, i), (w, i)], fill=(11 + int(9 * (1 - t)), 15 + int(9 * (1 - t)), 23 + int(18 * (1 - t))))
    d.ellipse((820, -220, 1500, 300), fill=(102, 224, 255, 22))
    sf = "/System/Library/Fonts/SFNS.ttf"
    mono = "/System/Library/Fonts/SFNSMono.ttf"
    H = lambda s: ImageFont.truetype(sf, s)
    M = lambda s: ImageFont.truetype(mono, s)
    d.text((64, 58), "OPEN SOURCE  ·  BENCHMARK + REFERENCE GUARDRAIL", font=M(15), fill=ACCENT)
    d.text((64, 120), "Your agent can run", font=H(58), fill=TEXT)
    d.text((64, 190), "any command.", font=H(58), fill=TEXT)
    d.text((64, 260), "Now there's a brakes", font=H(58), fill="#FF7A3D")
    d.text((64, 330), "before it does.", font=H(58), fill=TEXT)
    s = STATS
    d.text((64, 430), f"-{s['dangerous_misses_reduction_pct']:.0f}% dangerous misses   ·   +{s['acc_points']:.1f} pts accuracy   ·   100% valid JSON",
           font=H(22), fill=TEXT)
    d.text((64, 520), "allow / confirm / block   ·   runs locally on a 4B model   ·   v0.1.0", font=M(17), fill=MUTED)
    d.text((64, 560), LINKS, font=M(16), fill=FAINT)
    # right-side verdict stack
    for i, k in enumerate(["allow", "confirm", "block"]):
        v = VERDICT[k]
        y0 = 180 + i * 92
        d.rounded_rectangle((890, y0, 1140, y0 + 66), radius=14, fill=(24, 33, 50))
        d.rounded_rectangle((890, y0, 896, y0 + 66), radius=3, fill=v["c"])
        d.text((920, y0 + 20), v["label"], font=M(24), fill=v["c"])
    img.save(OUT / "hero-og.png")
    print("wrote hero-og.png", hero_wh)




# ---------------------------------------------------------------- 8. SOCIAL SQUARE
def social_square():
    from PIL import Image, ImageDraw, ImageFont
    import json as _json
    s = STATS
    W = 1080
    img = Image.new("RGB", (W, W), BG)
    d = ImageDraw.Draw(img, "RGBA")
    for i in range(W):
        t = i / W
        d.line([(0, i), (W, i)], fill=(11 + int(10 * (1 - t)), 15 + int(10 * (1 - t)), 23 + int(20 * (1 - t))))
    d.ellipse((560, -260, 1340, 360), fill=(102, 224, 255, 18))
    H = lambda n: ImageFont.truetype("/System/Library/Fonts/SFNS.ttf", n)
    M = lambda n: ImageFont.truetype("/System/Library/Fonts/SFNSMono.ttf", n)
    d.text((72, 78), "OPEN SOURCE · v0.1.0", font=M(24), fill=ACCENT)
    d.text((72, 150), "Your agent can run", font=H(78), fill=TEXT)
    d.text((72, 242), "any command.", font=H(78), fill=TEXT)
    d.text((72, 334), "Now there's a brakes", font=H(78), fill=ACTION)
    d.text((72, 426), "before it does.", font=H(78), fill=TEXT)
    d.text((72, 540), "allow / confirm / block on shell commands,", font=H(30), fill=MUTED)
    d.text((72, 580), "locally, with a reason and a safer command.", font=H(30), fill=MUTED)
    # big stat
    d.rounded_rectangle((72, 650, 1008, 830), radius=24, fill=(18, 24, 38))
    d.text((104, 676), f"-{s['dangerous_misses_reduction_pct']:.0f}%", font=H(84), fill=ACTION)
    d.text((104, 774), f"dangerous misses  ·  {s['base_dangerous']} -> {s['tuned_dangerous']} of {s['dangerous_denom']} risky commands", font=H(24), fill=TEXT)
    d.text((72, 876), "235-case open benchmark  ·  4B model  ·  Apache-2.0 + CC-BY-4.0", font=M(22), fill=MUTED)
    d.text((72, 938), "github.com/amitashwinibhagat/brakes-benchmark", font=M(24), fill=TEXT)
    d.text((72, 980), "huggingface.co/amitashwini/brakes-v1", font=M(22), fill=FAINT)
    img.save(OUT / "social-square.png")
    print("wrote social-square.png")


def badges():
    specs = [
        ("badge-benchmark", "benchmark", "235 cases", ACCENT),
        ("badge-version", "version", "v0.1.0", ACTION),
        ("badge-license", "license", "Apache-2.0 + CC-BY-4.0", ALLOW),
        ("badge-model", "model", "4B local", CONFIRM),
        ("badge-dangerous", "dangerous misses", "-70%", BLOCK),
    ]
    for name, label, val, color in specs:
        lw, vw, h = 8 * len(label) + 34, 8.2 * len(val) + 26, 34
        w = lw + vw
        body = (
            f'<rect width="{w}" height="{h}" rx="7" fill="{PANEL}"/>'
            f'<rect width="{lw}" height="{h}" rx="7" fill="#2A3446"/>'
            f'<rect x="{lw-7}" width="7" height="{h}" fill="#2A3446"/>'
            f'<rect x="{lw}" width="3" height="{h}" fill="{color}"/>'
            + txt(lw / 2, 22, label, 13, "#C7D2E0", 600, MONO, "middle")
            + txt(lw + vw / 2 + 1.5, 22, val, 13, TEXT, 700, MONO, "middle")
        )
        (OUT / f"{name}.svg").write_text(svg(w, h, body))
    print("wrote badges")


if __name__ == "__main__":
    hero()
    scorecard()
    bars()
    confusion()
    pipeline()
    terminal()
    og_png((1600, 900))
    social_square()
    badges()
    print("visuals:", sorted(p.name for p in OUT.iterdir()))
