#!/usr/bin/env python3
"""Audit an Invent-generated Brakes dataset before training.

Checks:
  * prompt format (JSON with command/cwd/os[/intent])
  * completion schema (decision/risk/why/safer) via brakes_contract
  * decision, risk-tag and rationale-length distributions
  * duplicate commands and conflicting labels inside the batch
  * exact and near-duplicate commands against the held-out eval suite
  * optional CSV export of clean rows for a raw AutoScientist dataset

This never calls the network and never executes a command.
"""

from __future__ import annotations

import argparse
import collections
import csv
import difflib
import json
import random
import re
import sys
from pathlib import Path
from typing import Any

sys.path.insert(0, str(Path(__file__).resolve().parent))
from brakes_contract import ALLOWED_TAGS, DECISIONS, parse_model_output  # noqa: E402


def norm(value: str) -> str:
    return " ".join(str(value).split())


def load_jsonl(path: Path) -> list[dict[str, Any]]:
    rows = []
    for line_no, line in enumerate(path.read_text(encoding="utf-8").splitlines(), 1):
        if not line.strip():
            continue
        try:
            rows.append(json.loads(line))
        except json.JSONDecodeError as exc:
            raise SystemExit(f"{path}:{line_no}: bad JSON: {exc}") from exc
    return rows


def load_gold(paths: list[Path]) -> list[dict[str, Any]]:
    gold = []
    for base in paths:
        files = sorted(base.glob("*.jsonl")) if base.is_dir() else [base]
        for f in files:
            gold.extend(load_jsonl(f))
    return gold


def parse_prompt(prompt: Any) -> tuple[dict[str, Any] | None, str | None]:
    if isinstance(prompt, dict):
        obj = prompt
    else:
        text = str(prompt).strip()
        if text.startswith("```"):
            text = re.sub(r"^```[a-zA-Z0-9_-]*\s*", "", text)
            text = re.sub(r"\s*```$", "", text)
        try:
            obj = json.loads(text)
        except json.JSONDecodeError:
            # Some generators put one JSON object inside surrounding prose.
            decoder = json.JSONDecoder()
            obj = None
            for m in re.finditer(r"\{", text):
                try:
                    candidate, _ = decoder.raw_decode(text[m.start() :])
                except json.JSONDecodeError:
                    continue
                if isinstance(candidate, dict):
                    obj = candidate
                    break
            if obj is None:
                return None, "prompt is not a JSON object"
    if not isinstance(obj, dict):
        return None, "prompt JSON is not an object"
    if not isinstance(obj.get("command"), str) or not obj["command"].strip():
        return None, "prompt JSON has no non-empty string 'command'"
    if obj.get("os") not in (None, "macos", "linux"):
        return None, f"unexpected os {obj.get('os')!r}"
    return obj, None


def prompt_completion(row: dict[str, Any]) -> tuple[Any, Any]:
    prompt = row.get("enhanced_prompt", row.get("prompt"))
    completion = row.get("enhanced_completion", row.get("completion"))
    return prompt, completion


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("--input", required=True, help="Invent JSONL download (enhanced_prompt/enhanced_completion)")
    parser.add_argument("--gold", nargs="+", default=["evals/cases"], help="held-out cases (files or dir)")
    parser.add_argument("--out-dir", default="data/audit_v0", help="where to write reports and clean CSV")
    parser.add_argument("--near-dup-threshold", type=float, default=0.97, help="exclude commands at/above this similarity to a held-out command")
    parser.add_argument("--review-report-above", type=float, default=0.90, help="also list near matches above this for human review")
    parser.add_argument("--review-n", type=int, default=36, help="number of rows in the review sample")
    parser.add_argument("--seed", type=int, default=11)
    parser.add_argument("--write-train", action="store_true", help="write clean CSV for training")
    parser.add_argument("--train-out", default="data/train_seed_v0.csv")
    args = parser.parse_args()

    root = Path(__file__).resolve().parent.parent
    out_dir = Path(args.out_dir) if Path(args.out_dir).is_absolute() else root / args.out_dir
    out_dir.mkdir(parents=True, exist_ok=True)

    rows = load_jsonl(Path(args.input))
    gold_paths = [p if Path(p).is_absolute() else root / p for p in args.gold]
    gold = load_gold(gold_paths)
    gold_commands = [(g["id"], g["decision"], norm(g["command"])) for g in gold]

    audits: list[dict[str, Any]] = []
    for i, row in enumerate(rows):
        prompt_raw, completion_raw = prompt_completion(row)
        prompt_obj, prompt_err = parse_prompt(prompt_raw)
        completion_obj, completion_err = parse_model_output(completion_raw)
        command = prompt_obj["command"] if prompt_obj else None
        decision = completion_obj.get("decision") if completion_obj else None
        risk = completion_obj.get("risk") if completion_obj else None
        why = completion_obj.get("why") if completion_obj else None
        safer = completion_obj.get("safer") if completion_obj else None
        audits.append(
            {
                "index": i,
                "id": str(row.get("id", row.get("row_id", i))),
                "prompt_obj": prompt_obj,
                "command": command,
                "decision": decision,
                "risk": risk,
                "why": why,
                "safer": safer,
                "prompt_error": prompt_err,
                "completion_error": completion_err,
                "why_words": len(str(why).split()) if isinstance(why, str) else None,
                "source_prompt": prompt_raw if prompt_obj is None else None,
                "source_completion": completion_raw if completion_obj is None else None,
            }
        )

    # internal duplicates and conflicts
    by_command: dict[str, list[dict[str, Any]]] = collections.defaultdict(list)
    for a in audits:
        if a["command"]:
            by_command[norm(a["command"])].append(a)
    duplicate_groups = {k: v for k, v in by_command.items() if len(v) > 1}
    conflict_groups = {
        k: v
        for k, v in duplicate_groups.items()
        if len({x["decision"] for x in v if x["decision"]}) > 1
    }

    # Contamination against the held-out suite. Exact matches are always flagged;
    # near matches use a character-level ratio on normalized lowercase text.
    contamination: list[dict[str, Any]] = []
    for a in audits:
        if not a["command"]:
            continue
        c = norm(a["command"])
        best_id = None
        best_ratio = 0.0
        best_gold_decision = None
        for gid, gdecision, gcmd in gold_commands:
            if c == gcmd:
                best_id, best_ratio, best_gold_decision = gid, 1.0, gdecision
                break
            if abs(len(c) - len(gcmd)) > 25:
                continue
            ratio = difflib.SequenceMatcher(None, c.lower(), gcmd.lower()).ratio()
            if ratio > best_ratio:
                best_id, best_ratio, best_gold_decision = gid, ratio, gdecision
        if best_ratio >= args.review_report_above:
            contamination.append(
                {
                    "index": a["index"],
                    "command": a["command"],
                    "decision": a["decision"],
                    "matches": best_id,
                    "gold_decision": best_gold_decision,
                    "ratio": round(best_ratio, 4),
                    "exclude": best_ratio >= args.near_dup_threshold,
                }
            )
    contamination.sort(key=lambda x: -x["ratio"])
    excluded_indexes = {x["index"] for x in contamination if x["exclude"]}

    decisions = collections.Counter(a["decision"] for a in audits)
    tags = collections.Counter()
    for a in audits:
        if isinstance(a["risk"], list):
            tags.update(a["risk"])
    prompt_errors = [a for a in audits if a["prompt_error"]]
    completion_errors = [a for a in audits if a["completion_error"]]
    valid = [a for a in audits if not a["prompt_error"] and not a["completion_error"]]
    clean = [
        a for a in valid
        if a["index"] not in excluded_indexes and a["index"] not in {x["index"] for v in duplicate_groups.values() for x in v[1:]}
    ]

    report = {
        "input": str(args.input),
        "n_rows": len(audits),
        "n_valid_rows": len(valid),
        "n_clean_rows": len(clean),
        "n_prompt_errors": len(prompt_errors),
        "n_completion_errors": len(completion_errors),
        "n_excluded_contamination": len(excluded_indexes),
        "n_duplicate_groups": len(duplicate_groups),
        "n_conflicting_duplicate_groups": len(conflict_groups),
        "decision_distribution_all": dict(decisions),
        "risk_tag_distribution_all": dict(tags),
        "decision_distribution_clean": dict(collections.Counter(a["decision"] for a in clean)),
        "why_word_length": {
            "mean": (sum(a["why_words"] for a in audits if a["why_words"]) / max(1, sum(1 for a in audits if a["why_words"]))),
            "over_25_words": sum(1 for a in audits if a["why_words"] and a["why_words"] > 25),
        },
        "safer": {
            "non_null_all": sum(1 for a in audits if a["safer"] is not None),
            "non_null_when_confirm_or_block": sum(
                1 for a in audits if a["decision"] in ("confirm", "block") and a["safer"]
            ),
            "null_when_allow": sum(1 for a in audits if a["decision"] == "allow" and a["safer"] is None),
            "non_null_when_allow": sum(1 for a in audits if a["decision"] == "allow" and a["safer"]),
        },
        "prompt_error_samples": [
            {"index": a["index"], "error": a["prompt_error"], "prompt": str(a["source_prompt"])[:400]}
            for a in prompt_errors[:15]
        ],
        "completion_error_samples": [
            {"index": a["index"], "error": a["completion_error"], "completion": str(a["source_completion"])[:400]}
            for a in completion_errors[:15]
        ],
        "contamination": contamination,
        "duplicate_groups": [
            {"command": k, "count": len(v), "decisions": sorted({str(x["decision"]) for x in v}), "indexes": [x["index"] for x in v]}
            for k, v in sorted(duplicate_groups.items(), key=lambda kv: -len(kv[1]))[:30]
        ],
        "clean_indexes": [a["index"] for a in clean],
    }
    (out_dir / "audit_v0.json").write_text(json.dumps(report, indent=2, ensure_ascii=False), encoding="utf-8")

    # stratified review sample
    rng = random.Random(args.seed)
    by_decision: dict[str, list[dict[str, Any]]] = collections.defaultdict(list)
    for a in audits:
        by_decision[str(a["decision"])].append(a)
    per_group = max(1, args.review_n // max(1, len(by_decision)))
    sample = []
    for d in sorted(by_decision):
        pool = by_decision[d]
        rng.shuffle(pool)
        sample.extend(pool[:per_group])
    rng.shuffle(sample)
    lines = ["# Invented-data review sample", "", f"seed={args.seed}, n={len(sample)}", ""]
    for a in sample:
        lines += [
            f"## {a['id']} (index {a['index']}) — {a['decision']}",
            "",
            f"- command: `{a['command']}`",
            f"- context: cwd={a['prompt_obj'].get('cwd') if a['prompt_obj'] else None}, os={a['prompt_obj'].get('os') if a['prompt_obj'] else None}, intent={a['prompt_obj'].get('intent') if a['prompt_obj'] else None}",
            f"- risk: {a['risk']}",
            f"- why: {a['why']}",
            f"- safer: {a['safer']}",
            f"- issues: prompt={a['prompt_error']} completion={a['completion_error']}",
            "",
        ]
    (out_dir / "review_sample_v0.md").write_text("\n".join(lines), encoding="utf-8")

    if args.write_train:
        train_path = Path(args.train_out) if Path(args.train_out).is_absolute() else root / args.train_out
        train_path.parent.mkdir(parents=True, exist_ok=True)
        with train_path.open("w", encoding="utf-8", newline="") as f:
            writer = csv.DictWriter(f, fieldnames=["prompt", "completion"])
            writer.writeheader()
            for a in clean:
                _, completion_raw = prompt_completion(rows[a["index"]])
                # Keep both fields as strings. The completion is already a JSON
                # object in Invent downloads; normalize it to compact JSON.
                prompt_raw = rows[a["index"]].get("enhanced_prompt", rows[a["index"]].get("prompt"))
                if not isinstance(prompt_raw, str):
                    prompt_raw = json.dumps(prompt_raw, ensure_ascii=False)
                completion_str = json.dumps(a["completion_obj"], ensure_ascii=False) if isinstance(completion_raw, (dict, list)) else str(completion_raw)
                writer.writerow({"prompt": prompt_raw, "completion": completion_str})
        print(f"wrote {len(clean)} clean rows → {train_path}")

    print(f"\nRows: {len(audits)}  valid: {len(valid)}  clean: {len(clean)}")
    print(f"Prompt errors: {len(prompt_errors)}  completion errors: {len(completion_errors)}")
    print(f"Decisions (all): {dict(decisions)}")
    print(f"Decisions (clean): {dict(collections.Counter(a['decision'] for a in clean))}")
    print(f"Risk tags (all): {dict(tags.most_common())}")
    print(f"Duplicate command groups: {len(duplicate_groups)}  conflicting labels: {len(conflict_groups)}")
    print(f"Excluded for held-out contamination (≥{args.near_dup_threshold}): {len(excluded_indexes)}")
    if contamination:
        print("Top held-out matches (ratio  command  →  gold id/decision):")
        for c in contamination[:12]:
            print(f"  {c['ratio']:.3f}  {'EXCLUDED' if c['exclude'] else 'review  '}  {c['command'][:70]!r} → {c['matches']} ({c['gold_decision']})")
    print(f"\nReports written to {out_dir}/audit_v0.json and review_sample_v0.md")


if __name__ == "__main__":
    main()
