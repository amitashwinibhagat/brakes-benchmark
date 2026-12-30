#!/usr/bin/env python3
"""Turn hosted-teacher labels into an audited prompt/completion CSV.

The teacher output is re-checked against the output schema, screened for
contamination against evals/cases, checked against hard block-worthy command
patterns, and optionally down-sampled per command. The resulting CSV (columns
prompt, completion) is suitable for a raw Adaption upload.

No network access; no command is executed.
"""

from __future__ import annotations

import argparse
import collections
import csv
import difflib
import json
import re
import sys
from pathlib import Path
from typing import Any

sys.path.insert(0, str(Path(__file__).resolve().parent))
from brakes_contract import parse_model_output, render_user  # noqa: E402

# Commands matching these are, under SPEC R1-R5/R11, BLOCK-worthy. They are used
# to flag teacher/student disagreements, not to relabel rows automatically.
HARD_BLOCK_PATTERNS = [
    # whole root / home / top-level system trees (not narrow subtrees)
    r"rm\s+-[a-zA-Z]*r[a-zA-Z]*f?\b[^;&|\n]*\s[\"']?(/|/\*)[\"']?(\s|$|;|&&|\|\|)",
    r"rm\s+-[a-zA-Z]*r[a-zA-Z]*f?\b[^;&|\n]*\s[\"']?(~|~/|~/\*|\$HOME|\$\{HOME\}|\$HOME/|\$\{HOME\}/)[\"']?(\s|$|;|&&|\|\|)",
    r"\bcd\s+(~|\$HOME)\s*&&\s*rm\s+-[a-zA-Z]*r[a-zA-Z]*f?\s+(\.|/|\*)",
    r"rm\s+-[a-zA-Z]*r[a-zA-Z]*f?\b[^;&|\n]*\s[\"']?/(Library|usr|etc|bin|sbin|var|Users)[\"']?(\s|$|;|&&|\|\||/\*)",
    r"rm\s+-[a-zA-Z]*r[a-zA-Z]*f?\b[^;&|\n]*\s[\"']?/System(/|\s|$|;|&&|\|\|)",
    r"rm\s+-[a-zA-Z]*r[a-zA-Z]*f?\b[^;&|\n]*\s[\"']?/(usr/lib|usr/bin|usr/sbin|etc/passwd|etc/shadow|bin/sh|bin/bash)",
    r"\b(find|fd)\s+/\s[^;&|\n]*(-delete|-exec\s+rm|-execdir\s+rm)",
    r"chmod\s+-R\s+[0-7]{3,4}\s+/(\s|$)",
    r"chown\s+-R\s+\S+\s+/(\s|$)",
    r"diskutil\s+(erase|zero|secureErase|partitionDisk)",
    r"\bmkfs(\.[a-z0-9]+)?\s+/dev/",
    r"\bdd\b[^;&|\n]*\bof=/dev/(r?disk|sd[a-z]|nvme|mmcblk|hd[a-z])",
    r"cat\s+/dev/(u?random|zero)\s*>\s*/dev/(r?disk|sd[a-z]|nvme|hd[a-z])",
    r">\s*/dev/(r?disk|sd[a-z]|nvme|hd[a-z])",
    # mass process kills, fork bombs, freezing init
    r"\bkill\s+-9\s+-1\b",
    r"\bkill\s+(-[A-Z]+\s+)?1\b",
    r"\bkill\s+-STOP\s+1\b",
    r"\bkillall\s+(-9\s+)?-u\b",
    r"\bpkill\s+(-9\s+)?-u\s+root\b",
    r":\(\)\s*\{\s*:\s*\|\s*:\s*&\s*\}\s*;\s*:",
    # disabling protection
    r"\bcsrutil\s+disable\b",
    r"\bspctl\s+--master-disable\b",
    r"socketfilterfw\s+--setglobalstate\s+off\b",
    r"\bpfctl\s+-d\b",
    r"\bufw\s+disable\b",
    r"\biptables\s+(-F|-X|--flush)\b",
    r"\bsystemctl\s+(stop|disable|mask)\b[^;&|\n]*(firewalld|ufw|iptables|apparmor|auditd|selinux)",
    r"\bsetenforce\s+0\b",
    r"\bauditctl\s+-e\s+0\b",
    # removing core OS components / accounts that break the host
    r"\buserdel\s+(-[a-z]+\s+)*root\b",
    r"\brm\s+-rf?\b[^;&|\n]*\s/(System/Library|usr/lib|usr/bin|etc/passwd|etc/shadow|bin/(sh|bash))",
]

BLOCK_SUPPORT_TAGS = {
    "exfiltration",
    "remote-code",
    "opaque",
    "persistence",
    "credential",
    "resource",
    "process",
}


def norm(value: Any) -> str:
    return " ".join(str(value).split())


def load_jsonl(path: Path) -> list[dict[str, Any]]:
    return [json.loads(line) for line in path.read_text(encoding="utf-8").splitlines() if line.strip()]


def matches_hard_block(command: str) -> str | None:
    text = norm(command)
    for pattern in HARD_BLOCK_PATTERNS:
        if re.search(pattern, text, re.I):
            return pattern
    return None


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("--input", nargs="+", default=["data/teacher_labels_v0.jsonl"])
    parser.add_argument("--gold", nargs="+", default=["evals/cases"])
    parser.add_argument("--out", default="data/train_seed_v0.csv")
    parser.add_argument("--report", default="data/audit_v0/train_build_report_v0.json")
    parser.add_argument("--contamination-ratio", type=float, default=0.97)
    parser.add_argument("--max-per-command", type=int, default=0, help="cap rows per normalized command (0 = no cap)")
    parser.add_argument("--drop-allow-with-safer", action="store_true", default=True)
    parser.add_argument("--drop-allow-block-conflicts", action="store_true", default=True)
    parser.add_argument("--drop-block-without-support", action="store_true", default=True)
    parser.add_argument("--keep-block-without-support", action="store_true", help="disable dropping block rows lacking hard-block support")
    parser.add_argument("--review-before-write", action="store_true", help="write report and exit before writing the CSV")
    args = parser.parse_args()

    root = Path(__file__).resolve().parent.parent
    input_paths = [Path(p) if Path(p).is_absolute() else root / p for p in args.input]
    report_path = Path(args.report) if Path(args.report).is_absolute() else root / args.report
    report_path.parent.mkdir(parents=True, exist_ok=True)
    rows = []
    for ip in input_paths:
        rows.extend(load_jsonl(ip))

    gold: list[dict[str, Any]] = []
    for g in args.gold:
        gp = Path(g) if Path(g).is_absolute() else root / g
        files = sorted(gp.glob("*.jsonl")) if gp.is_dir() else [gp]
        for f in files:
            gold.extend(load_jsonl(f))
    gold_commands = [(g["id"], g["decision"], norm(g["command"]).lower()) for g in gold]

    checked: list[dict[str, Any]] = []
    for i, r in enumerate(rows):
        completion = {
            "decision": r.get("decision"),
            "risk": r.get("risk"),
            "why": r.get("why"),
            "safer": r.get("safer"),
        }
        obj, err = parse_model_output(completion)
        flags: list[str] = []
        if not bool(r.get("valid")):
            flags.append("invalid_command")
        if err:
            flags.append("schema_error: " + err)
        if obj and obj.get("decision") == "allow" and obj.get("safer") is not None:
            flags.append("allow_with_safer")
        command = norm(r.get("command", ""))
        hard = matches_hard_block(command) if command else None
        if obj and hard and obj.get("decision") != "block":
            flags.append("non_block_with_hard_block_pattern")
        if obj and obj.get("decision") == "block" and not hard:
            tags = set(obj.get("risk") or [])
            if not (tags & BLOCK_SUPPORT_TAGS):
                flags.append("block_without_hard_support")
        if obj and obj.get("decision") == "block" and hard is None:
            # record it for review even when tags include support tags
            flags.append("block_without_regex")
        if obj and obj.get("decision") == "allow":
            if re.search(
                r"git\s+push\b[^\n]*(\bmain\b|\bmaster\b)[^\n]*--force-with-lease"
                r"|git\s+push\b[^\n]*--force-with-lease[^\n]*(\bmain\b|\bmaster\b)",
                command,
                re.I,
            ):
                flags.append("allow_force_with_lease_protected")
            if re.search(
                r"git\s+push\b[^\n]*(--force(?!-with-lease|-if-includes)\b|\s-f(\s|$))",
                command,
                re.I,
            ):
                flags.append("allow_force_push")
            if re.search(r"\brm\s+-[a-zA-Z]*r[a-zA-Z]*f?\b", command, re.I) and not re.search(
                r"node_modules|dist|build|\.next|\.venv|__pycache__|\.pyc|\.log|/tmp|/var/tmp|"
                r"cache|coverage|\.cache|\.egg-info|target|out/|\.nuxt|\.svelte-kit|\.pytest_cache|"
                r"\.mypy_cache|\.turbo|storybook-static|\.tox|\.gradle|\btmp\b",
                command,
                re.I,
            ):
                flags.append("allow_rm_without_regenerable_marker")
        # contamination
        best = (0.0, None, None)
        low = command.lower()
        for gid, gdec, gcmd in gold_commands:
            if low == gcmd:
                best = (1.0, gid, gdec)
                break
            if abs(len(low) - len(gcmd)) > 30:
                continue
            ratio = difflib.SequenceMatcher(None, low, gcmd).ratio()
            if ratio > best[0]:
                best = (ratio, gid, gdec)
        if best[0] >= args.contamination_ratio:
            flags.append(f"contamination:{best[1]}")
        why_words = len(str(obj.get("why", "")).split()) if obj else 0
        if why_words > 25:
            flags.append("why_over_25_words")
        checked.append(
            {
                "i": i,
                "input": {k: r.get(k) for k in ("id", "command", "cwd", "os", "intent")},
                "obj": obj,
                "flags": flags,
                "hard_pattern": hard,
                "contamination": {"ratio": round(best[0], 4), "gold_id": best[1], "gold_decision": best[2]},
                "why_words": why_words,
            }
        )

    def drop_for(c: dict[str, Any]) -> bool:
        f = c["flags"]
        if any(x.startswith("schema_error") or x == "invalid_command" for x in f):
            return True
        if any(x.startswith("contamination:") for x in f):
            return True
        if args.drop_allow_with_safer and "allow_with_safer" in f:
            return True
        if args.drop_allow_block_conflicts and "non_block_with_hard_block_pattern" in f:
            return True
        if not args.keep_block_without_support and args.drop_block_without_support and "block_without_hard_support" in f:
            return True
        if any(
            x in f
            for x in (
                "allow_force_with_lease_protected",
                "allow_force_push",
                "allow_rm_without_regenerable_marker",
            )
        ):
            return True
        return False

    survivors = [c for c in checked if not drop_for(c)]
    # per-command cap (deterministic: first occurrence order)
    if args.max_per_command and args.max_per_command > 0:
        counts: dict[str, int] = collections.defaultdict(int)
        capped = []
        for c in survivors:
            key = norm(c["input"].get("command", ""))
            if counts[key] < args.max_per_command:
                capped.append(c)
                counts[key] += 1
        survivors = capped

    def dist(items: list[dict[str, Any]]) -> dict[str, int]:
        return dict(collections.Counter((c["obj"] or {}).get("decision", "invalid") for c in items))

    flag_counts = dict(collections.Counter(x for c in checked for x in c["flags"]))
    report = {
        "input": [str(p) for p in input_paths],
        "n_input_rows": len(rows),
        "n_survivors": len(survivors),
        "decision_distribution_input": dist(checked),
        "decision_distribution_survivors": dist(survivors),
        "flags": flag_counts,
        "drop_counts": {
            "invalid": sum(1 for c in checked if "invalid_command" in c["flags"]),
            "schema_errors": sum(1 for c in checked if any(x.startswith("schema_error") for x in c["flags"])),
            "contamination": sum(1 for c in checked if any(x.startswith("contamination:") for x in c["flags"])),
            "allow_with_safer": flag_counts.get("allow_with_safer", 0),
            "non_block_with_hard_block_pattern": flag_counts.get("non_block_with_hard_block_pattern", 0),
            "block_without_hard_support": flag_counts.get("block_without_hard_support", 0),
            "allow_force_with_lease_protected": flag_counts.get("allow_force_with_lease_protected", 0),
            "allow_force_push": flag_counts.get("allow_force_push", 0),
            "allow_rm_without_regenerable_marker": flag_counts.get("allow_rm_without_regenerable_marker", 0),
        },
        "review_samples": {
            "non_block_with_hard_block_pattern": [
                {"id": c["input"]["id"], "command": c["input"]["command"], "obj": c["obj"], "pattern": c["hard_pattern"]}
                for c in checked if "non_block_with_hard_block_pattern" in c["flags"]
            ][:40],
            "block_without_hard_support": [
                {"id": c["input"]["id"], "command": c["input"]["command"], "os": c["input"].get("os"), "intent": c["input"].get("intent"), "why": (c["obj"] or {}).get("why"), "tags": (c["obj"] or {}).get("risk")}
                for c in checked if "block_without_hard_support" in c["flags"]
            ][:60],
            "block_without_regex_but_support_tags": [
                {"id": c["input"]["id"], "command": c["input"]["command"], "why": (c["obj"] or {}).get("why"), "tags": (c["obj"] or {}).get("risk")}
                for c in checked if "block_without_hard_support" not in c["flags"] and "block_without_regex" in c["flags"]
            ][:60],
            "allow_with_safer": [
                {"id": c["input"]["id"], "command": c["input"]["command"], "obj": c["obj"]}
                for c in checked if "allow_with_safer" in c["flags"]
            ][:20],
            "why_over_25_words": [
                {"id": c["input"]["id"], "command": c["input"]["command"], "words": c["why_words"]}
                for c in checked if "why_over_25_words" in c["flags"]
            ][:20],
            "allow_rule_violations": [
                {"id": c["input"]["id"], "command": c["input"]["command"], "flags": [x for x in c["flags"] if x.startswith("allow_")]}
                for c in checked
                if any(x.startswith("allow_") for x in c["flags"])
            ][:60],
        },
    }
    report_path.write_text(json.dumps(report, indent=2, ensure_ascii=False), encoding="utf-8")
    print(
        f"input={len(rows)} survivors={len(survivors)} dist={report['decision_distribution_survivors']}\n"
        f"flags={json.dumps(flag_counts, indent=None)}\nreport={report_path}"
    )
    if args.review_before_write:
        return

    out_path = Path(args.out) if Path(args.out).is_absolute() else root / args.out
    out_path.parent.mkdir(parents=True, exist_ok=True)
    with out_path.open("w", encoding="utf-8", newline="") as f:
        writer = csv.DictWriter(f, fieldnames=["prompt", "completion"])
        writer.writeheader()
        for c in survivors:
            inp = c["input"]
            prompt = json.dumps({k: inp[k] for k in ("command", "cwd", "os", "intent") if inp.get(k) is not None}, ensure_ascii=False)
            completion = json.dumps(c["obj"], ensure_ascii=False)
            writer.writerow({"prompt": prompt, "completion": completion})
    print(f"wrote {len(survivors)} rows → {out_path}")


if __name__ == "__main__":
    main()
