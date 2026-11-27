"""Move or rename a document and rewrite every reference to it.

Renumbering a standard, archiving a superseded one or merging directories
breaks links unless every reference moves with the file. This tool does the
`git mv` and rewrites, across all tracked text files:

1. relative markdown links that resolve to the document (recomputed per file);
2. repository-relative paths (`docs/01_Standards/X.md`) and docs-relative paths
   (`01_Standards/X.md`) written in code comments, configs, CLAUDE.md, ...;
3. the bare filename, when the filename changes and is unique in the repository;
4. the moved document's own outgoing relative links (its directory changed).

`--also-dir` applies rules 2–3 to extra directories outside the repository
(for example an agent's memory directory). `--log FILE` appends
`<date>\t<old>\t<new>\t<reason>` so the move can be replayed later (e.g. on an
agent's memory once the branch merges) and so `adopt_frontmatter --moves` can date
the document from its pre-move history. `--dry-run` reports without writing.

    move_doc.py docs/01_Standards/0_06_Foo.md docs/01_Standards/0_26_Foo.md
    move_doc.py docs/01_Standards/1_04_Old.md docs/90_Archive/1_04_Old.md --also-dir ~/mem
"""

from __future__ import annotations

import argparse
import datetime as dt
import os
import re
import subprocess
import sys
from dataclasses import dataclass, field
from pathlib import Path

from govlib import REPO_ROOT, load_config

LINK_RE = re.compile(r"(\]\()([^)\s]+?)((?:\s+\"[^\"]*\")?\))")
BOUNDARY = r"(?<![\w./-])"


@dataclass
class Plan:
    old: Path
    new: Path
    changes: dict[Path, int] = field(default_factory=dict)


def tracked_files(root: Path) -> list[Path]:
    out = subprocess.run(["git", "ls-files", "-z"], cwd=root, capture_output=True, check=True)
    return [root / p for p in out.stdout.decode().split("\0") if p]


def read_text(path: Path) -> str | None:
    try:
        return path.read_text(encoding="utf-8")
    except (UnicodeDecodeError, OSError):
        return None


def _rewrite_links(text: str, file_dir_before: Path, file_dir_after: Path, old: Path,
                   new: Path) -> tuple[str, int]:
    """Rewrite relative markdown links; `file_dir_*` differ only for the moved file itself."""
    count = 0

    def sub(m: re.Match[str]) -> str:
        nonlocal count
        target = m.group(2)
        if "://" in target or target.startswith(("mailto:", "#", "<")):
            return m.group(0)
        path_part, sep, anchor = target.partition("#")
        if not path_part:
            return m.group(0)
        resolved = Path(os.path.normpath(file_dir_before / path_part))
        if resolved == old:
            resolved = new
        elif file_dir_before == file_dir_after:
            return m.group(0)
        rewritten = os.path.relpath(resolved, file_dir_after).replace(os.sep, "/")
        if rewritten == path_part:
            return m.group(0)
        count += 1
        return f"{m.group(1)}{rewritten}{sep}{anchor}{m.group(3)}"

    return LINK_RE.sub(sub, text), count


def _rewrite_paths(text: str, replacements: list[tuple[str, str]]) -> tuple[str, int]:
    count = 0
    for old, new in replacements:
        pattern = re.compile(BOUNDARY + re.escape(old))
        text, n = pattern.subn(new, text)
        count += n
    return text, count


def plan_and_apply(root: Path, old: Path, new: Path, also_dirs: list[Path],
                   dry_run: bool = False) -> Plan:
    old, new = old.resolve(), new.resolve()
    if not old.is_file():
        raise SystemExit(f"{old} does not exist")
    if new.exists():
        raise SystemExit(f"{new} already exists")
    cfg = load_config(root)
    files = tracked_files(root)
    old_rel, new_rel = old.relative_to(root).as_posix(), new.relative_to(root).as_posix()
    replacements = [(old_rel, new_rel)]
    try:
        replacements.append((old.relative_to(cfg.docs_root).as_posix(),
                             new.relative_to(cfg.docs_root).as_posix()))
    except ValueError:
        pass
    if old.name != new.name and sum(1 for f in files if f.name == old.name) == 1:
        replacements.append((old.name, new.name))

    plan = Plan(old, new)
    pending: dict[Path, str] = {}
    for f in files:
        if not f.is_file():
            continue
        text = read_text(f)
        if text is None:
            continue
        is_moved = f.resolve() == old
        updated, n_links = text, 0
        if f.suffix == ".md":
            after_dir = new.parent if is_moved else f.parent
            updated, n_links = _rewrite_links(text, f.parent, after_dir, old, new)
        updated, n_paths = _rewrite_paths(updated, replacements)
        if is_moved or updated != text:
            pending[new if is_moved else f] = updated
            if n_links + n_paths:
                plan.changes[new if is_moved else f] = n_links + n_paths

    for d in also_dirs:
        for f in sorted(d.rglob("*")):
            if not f.is_file():
                continue
            text = read_text(f)
            if text is None:
                continue
            updated, n = _rewrite_paths(text, replacements)
            if n:
                pending[f] = updated
                plan.changes[f] = n

    if dry_run:
        return plan
    new.parent.mkdir(parents=True, exist_ok=True)
    subprocess.run(["git", "mv", str(old), str(new)], cwd=root, check=True)
    for path, text in pending.items():
        path.write_text(text, encoding="utf-8")
    return plan


def main() -> int:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawTextHelpFormatter)
    ap.add_argument("old")
    ap.add_argument("new")
    ap.add_argument("--also-dir", action="append", default=[], type=Path)
    ap.add_argument("--log", type=Path, help="append the move to this TSV log")
    ap.add_argument("--reason", default="", help="reason recorded in the log")
    ap.add_argument("--dry-run", action="store_true")
    args = ap.parse_args()
    root = REPO_ROOT
    plan = plan_and_apply(root, root / args.old, root / args.new,
                          [d.expanduser() for d in args.also_dir], args.dry_run)
    if args.log and not args.dry_run:
        log = args.log if args.log.is_absolute() else root / args.log
        with log.open("a", encoding="utf-8") as fh:
            fh.write(f"{dt.date.today().isoformat()}\t{args.old}\t{args.new}\t{args.reason}\n")
    verb = "would rewrite" if args.dry_run else "rewrote"
    for path, n in sorted(plan.changes.items()):
        shown = path.relative_to(root) if path.is_relative_to(root) else path
        print(f"  {verb} {n:3d} reference(s) in {shown}")
    total = sum(plan.changes.values())
    action = "would move" if args.dry_run else "moved"
    print(f"{action} {args.old} → {args.new}; {total} reference(s) in {len(plan.changes)} file(s)")
    return 0


if __name__ == "__main__":
    sys.exit(main())
