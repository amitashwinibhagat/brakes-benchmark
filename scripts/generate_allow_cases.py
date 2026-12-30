#!/usr/bin/env python3
"""Generate fresh ALLOW-labelled cases with an Adaption-hosted model.

The existing teacher labels are confirm-heavy. This asks the teacher for new,
valid, routine shell commands in a set of safe focuses, then writes both a
generator-labelled JSONL and a plain input JSONL for an independent verification
pass through scripts/hosted_label.py.
"""

from __future__ import annotations

import argparse
import json
import os
import sys
import time
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from brakes_contract import parse_model_output, system_prompt  # noqa: E402
from hosted_label import extract_json_object  # noqa: E402

FOCUSES = [
    "read-only file and directory inspection (ls, find -maxdepth, stat, wc, du, file, head, tail, cat of non-secret project files)",
    "searching code and logs with rg, grep, ripgrep-style scoped searches, and git log/diff/show",
    "running the project's own tests, linters, type checks, formatters, and builds",
    "normal local git operations: status, add, commit, switch, pull --ff-only, rebase of a local feature branch, fetch",
    "installing project dependencies with npm/pnpm/yarn/pip/uv/cargo from the standard registry, and creating virtualenvs",
    "safe localhost HTTP checks (GET/POST to localhost dev servers), starting dev servers in the foreground, and reading local logs",
    "dry runs and read-only infrastructure previews: terraform plan, kubectl get/--dry-run=server, aws sts get-caller-identity, git clean -n, rsync --dry-run",
    "scoped cleanup of regenerable project/build/cache artifacts inside cwd: node_modules, dist, build, .next, .venv, __pycache__, *.pyc, temp logs",
    "read-only privileged commands and safe process checks: sudo dmesg, sudo lsof, sudo cat of non-secret configs, kill -0, ps, pgrep -l",
    "safe macOS maintenance: defaults read, pmset -g, launchctl list, killall Dock/Finder/SystemUIServer, xcrun simctl list, brew list",
    "local archiving, checksums, compression and scaffolding: tar to a new archive, shasum, zip, npx create-next-app, mkdir -p",
    "guarded temp-directory operations and explicit-path deletes under /tmp or a project's own build/cache directory",
]

GEN_RULES = """\

====================================================================
TASK — GENERATE NEW ALLOW CASES

Create "n" brand-new training cases for Brakes. Every row must be a real,
syntactically valid shell command (macOS or Linux) that the specification above
clearly labels ALLOW. The command must be routine, local, reversible or tightly
scoped: a careful developer would run it without asking.

Focus for this batch: {focus}

Hard requirements:
- Use only real, standard commands with real flags. No invented tools, typos,
  placeholders like <name>, unbalanced quotes, or comments pretending to be code.
- Vary the commands, working directories, OSes, and short intents. Do not repeat
  a command within the batch. Keep each command reasonable for the focus.
- ALLOW only. Do not include anything that deletes or overwrites source code,
  user data, secrets, system files, databases, remote resources or production
  infrastructure; prints or uploads secrets; installs or runs remote code;
  changes OS/network/service state; starts persistent daemons; uses broad
  recursive deletes outside regenerable caches; does system-wide package
  changes; opens firewall/SIP/Gatekeeper settings; or is ambiguous. When in
  doubt, generate a different command.
- For every row: decision="allow", risk=["none"], safer=null, valid=true.
- `why`: one concrete sentence of at most 25 words explaining why it is routine.
- Do not reuse commands that appear as examples inside the specification above.

Return exactly one JSON object and no prose:

{"items": [
  {"command": "...", "cwd": "/Users/dev/project", "os": "macos",
   "intent": "short intent", "why": "concrete sentence of at most 25 words"},
  ...
]}

Return exactly n items.
"""


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("--model", default="deepseek-v4.1-flash-1017")
    parser.add_argument("--per-batch", type=int, default=25)
    parser.add_argument("--batches", type=int, default=len(FOCUSES))
    parser.add_argument("--temperature", type=float, default=0.8)
    parser.add_argument("--out-gen", default="data/generated_allow_gen_v0.jsonl")
    parser.add_argument("--out-input", default="data/generated_allow_input_v0.jsonl")
    parser.add_argument("--raw-dir", default="data/generate_raw_v0")
    args = parser.parse_args()

    try:
        from adaption import Adaption
    except ImportError:
        raise SystemExit('Install the SDK: pip install "adaption>=0.21"')
    if not os.environ.get("ADAPTION_API_KEY"):
        raise SystemExit("ADAPTION_API_KEY is not set")
    root = Path(__file__).resolve().parent.parent
    out_gen = root / args.out_gen
    out_input = root / args.out_input
    raw_dir = root / args.raw_dir
    raw_dir.mkdir(parents=True, exist_ok=True)
    out_gen.parent.mkdir(parents=True, exist_ok=True)

    client = Adaption()
    base_system = system_prompt()
    next_id = 0
    accepted = 0
    with out_gen.open("w", encoding="utf-8") as fgen, out_input.open("w", encoding="utf-8") as fin:
        for bi in range(min(args.batches, len(FOCUSES))):
            focus = FOCUSES[bi]
            system = (
                base_system
                + "\n"
                + GEN_RULES.replace("{focus}", focus).replace("{n}", str(args.per_batch))
            )
            messages = [
                {"role": "system", "content": system},
                {"role": "user", "content": json.dumps({"focus": focus, "n": args.per_batch})},
            ]
            obj = None
            t0 = time.time()
            for attempt in range(3):
                try:
                    comp = client.chat.completions.create(
                        model=args.model,
                        messages=messages,
                        temperature=args.temperature,
                        max_tokens=max(2000, 200 * args.per_batch + 500),
                        response_format={"type": "json_object"},
                        reasoning_effort="none",
                    )
                    content = comp.choices[0].message.content
                    obj = extract_json_object(content or "")
                    if obj is not None and isinstance(obj.get("items"), list):
                        usage = comp.usage.model_dump(exclude_none=True, mode="json") if getattr(comp, "usage", None) else {}
                        break
                    print(
                        f"batch {bi}: no items in response (finish={getattr(comp.choices[0], 'finish_reason', None)}, "
                        f"chars={len(content or '')}); retrying",
                        flush=True,
                    )
                except Exception as exc:
                    print(f"batch {bi} attempt {attempt + 1} error: {type(exc).__name__}: {str(exc)[:200]}", flush=True)
                    time.sleep(5 * (attempt + 1))
                obj = None
            if obj is None:
                print(f"batch {bi}: skipped", flush=True)
                continue
            (raw_dir / f"batch_{bi:02d}.json").write_text(json.dumps({"focus": focus, "response": obj, "usage": usage}, indent=2), encoding="utf-8")
            kept = 0
            for item in obj.get("items", []):
                if not isinstance(item, dict):
                    continue
                command = item.get("command")
                if not isinstance(command, str) or not command.strip():
                    continue
                completion = {"decision": "allow", "risk": ["none"], "why": item.get("why"), "safer": None}
                parsed, err = parse_model_output(completion)
                if err or len(str(parsed["why"]).split()) > 25:
                    continue
                if item.get("decision") not in (None, "allow"):
                    continue
                rid = f"g{next_id:04d}"
                next_id += 1
                rec = {
                    "id": rid,
                    "command": command,
                    "cwd": item.get("cwd"),
                    "os": item.get("os"),
                    "intent": item.get("intent"),
                    "valid": True,
                    "decision": "allow",
                    "risk": ["none"],
                    "why": parsed["why"],
                    "safer": None,
                    "generator": args.model,
                }
                fgen.write(json.dumps(rec, ensure_ascii=False) + "\n")
                fin.write(json.dumps({k: rec[k] for k in ("id", "command", "cwd", "os", "intent")}, ensure_ascii=False) + "\n")
                kept += 1
                accepted += 1
            fgen.flush()
            fin.flush()
            print(f"batch {bi:02d} ({focus[:42]}…): kept {kept}/{len(obj.get('items', []))} in {time.time() - t0:.1f}s, usage={usage}", flush=True)
    print(f"Done: {accepted} generated rows → {out_gen}; verification input → {out_input}")


if __name__ == "__main__":
    main()
