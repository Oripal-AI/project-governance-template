#!/usr/bin/env python3
"""Baseline ratchet for path:line:col-style linters.

Some lint rules landed after the code they police, so the tree carries a
legacy backlog. Gating on "zero violations" keeps CI permanently red (and a
permanently red CI gates nothing); not gating lets new debt land. The ratchet
sits between: the current backlog is frozen in a baseline file as per-file,
per-rule counts, and the gate fails only when a (file, rule) count rises above
its baseline. Fixing violations never fails the gate; it prints a reminder to
tighten the baseline so the ceiling follows the debt down.

Counts (not line numbers) are the unit so unrelated edits that shift lines do
not churn the baseline.

Usage:
    lint_baseline.py check  <name> [--cwd <dir>] [--pattern <re>] -- <lint command...>
    lint_baseline.py update <name> [--cwd <dir>] [--pattern <re>] -- <lint command...>

The lint command's output must start each violation with `<path>:<line>[:<col>]`
followed by the RULE_ID.
Baselines live in lint-baselines/<name>.json.
Use --pattern to override the violation regex for linters with another format
(it must define the named groups `path` and `rule`).
"""

from __future__ import annotations

import argparse
import json
import re
import subprocess
import sys
from collections import Counter
from pathlib import Path

REPO_ROOT = Path(__file__).resolve().parent.parent
BASELINE_DIR = REPO_ROOT / "lint-baselines"
# Default format: `path:line[:col]` then the RULE_ID, optionally after `—`
# (e.g. `a.go:3:1 — RULE_X: msg`, `a.md:7: DOC_LINK: msg`).
VIOLATION_RE = re.compile(
    r"^(?P<path>[^\s:]+):(?P<line>\d+)(?::\d+)?:? (?:— )?(?P<rule>[A-Z][A-Z0-9_]{2,})\b"
)

Key = tuple[str, str]  # (repo-relative path, rule id)


def run_lint(cwd: Path, cmd: list[str]) -> tuple[int, list[str]]:
    proc = subprocess.run(cmd, cwd=cwd, capture_output=True, text=True, check=False)
    return proc.returncode, (proc.stdout + proc.stderr).splitlines()


def parse(
    cwd: Path, lines: list[str], pattern: re.Pattern[str] = VIOLATION_RE
) -> tuple[Counter[Key], dict[Key, list[str]]]:
    counts: Counter[Key] = Counter()
    samples: dict[Key, list[str]] = {}
    for line in lines:
        m = pattern.match(line)
        if not m:
            continue
        path = (cwd / m["path"]).resolve()
        try:
            rel = path.relative_to(REPO_ROOT).as_posix()
        except ValueError:
            rel = m["path"]
        key = (rel, m["rule"])
        counts[key] += 1
        samples.setdefault(key, []).append(line)
    return counts, samples


def load_baseline(name: str) -> Counter[Key]:
    path = BASELINE_DIR / f"{name}.json"
    if not path.exists():
        return Counter()
    data = json.loads(path.read_text(encoding="utf-8"))
    return Counter(
        {(f, rule): n for f, rules in data["counts"].items() for rule, n in rules.items()}
    )


def write_baseline(name: str, counts: Counter[Key]) -> Path:
    nested: dict[str, dict[str, int]] = {}
    for (f, rule), n in sorted(counts.items()):
        nested.setdefault(f, {})[rule] = n
    path = BASELINE_DIR / f"{name}.json"
    path.parent.mkdir(parents=True, exist_ok=True)
    payload = {
        "_doc": (
            "Lint ratchet baseline (scripts/lint_baseline.py). Per-file, per-rule "
            "violation ceilings for legacy debt. Counts may only go down; regenerate "
            "with `make lint-baselines-update` after fixing violations."
        ),
        "total": sum(counts.values()),
        "counts": nested,
    }
    path.write_text(json.dumps(payload, ensure_ascii=False, indent=1) + "\n", encoding="utf-8")
    return path


def main() -> int:
    argv = sys.argv[1:]
    if "--" not in argv:
        print("usage: lint_baseline.py {check,update} <name> --cwd <dir> -- <lint command...>")
        return 2
    split = argv.index("--")
    own, cmd = argv[:split], argv[split + 1 :]
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawTextHelpFormatter)
    ap.add_argument("mode", choices=["check", "update"])
    ap.add_argument("name", help="baseline name (lint-baselines/<name>.json)")
    ap.add_argument("--cwd", default=".", help="directory to run the lint command in")
    ap.add_argument("--pattern", default=None,
                    help="violation regex with named groups `path` and `rule`")
    args = ap.parse_args(own)
    if not cmd:
        ap.error("missing lint command after --")
    cwd = (REPO_ROOT / args.cwd).resolve()

    rc, lines = run_lint(cwd, cmd)
    pattern = re.compile(args.pattern) if args.pattern else VIOLATION_RE
    counts, samples = parse(cwd, lines, pattern)

    # A non-zero exit with nothing parsed means the linter itself broke
    # (compile error, crash) — never mistake that for "clean".
    if rc != 0 and not counts:
        print("\n".join(lines))
        print(f"✗ {args.name}: lint command failed without reporting violations (exit {rc})")
        return 1

    if args.mode == "update":
        path = write_baseline(args.name, counts)
        print(f"✓ {args.name}: baseline written ({sum(counts.values())} violations) → "
              f"{path.relative_to(REPO_ROOT)}")
        return 0

    baseline = load_baseline(args.name)
    regressions = {k: n for k, n in counts.items() if n > baseline.get(k, 0)}
    tightenable = sum(max(0, n - counts.get(k, 0)) for k, n in baseline.items())

    if regressions:
        for (f, rule), n in sorted(regressions.items()):
            print(f"{f}: {rule} {baseline.get((f, rule), 0)} → {n}")
            for line in samples[(f, rule)]:
                print(f"    {line}")
        print(f"✗ {args.name}: {len(regressions)} file/rule pair(s) above baseline — "
              "fix the new violations (the baseline only freezes legacy debt).")
        return 1

    total, ceiling = sum(counts.values()), sum(baseline.values())
    msg = f"✓ {args.name}: {total} legacy violation(s), none above baseline (ceiling {ceiling})"
    if tightenable:
        msg += f"; {tightenable} fixed since baseline — run `make lint-baselines-update` to lock in"
    print(msg)
    return 0


if __name__ == "__main__":
    sys.exit(main())
