"""Add charter frontmatter to legacy documents, keeping their original headers.

For existing repositories adopting the charter. For each document without
frontmatter it derives:

- title    — the first `# ` heading;
- updated  — the date of the file's last git commit (verifiable, not guessed);
- version  — a `Version:` / `版本：` header field, else `--default-version`;
- status   — a `Status:` / `状态：` header field mapped onto the closed vocabulary
             by keyword, then checked against the layer's allowed statuses;
- owner    — `--owner`;
- doc_type — for numbered standards, inferred from the filename (TSR, Registry, …).

Documents whose status cannot be derived, or maps to a status the layer does
not allow (e.g. a design marked IMPLEMENTED without `folded_into`), are left
untouched and listed for a human decision. The original header lines stay in
the body; frontmatter is only prepended. `--dry-run` reports without writing.

    adopt_frontmatter.py docs/01_Standards --owner @lead [--dry-run]
"""

from __future__ import annotations

import argparse
import datetime as dt
import re
import subprocess
import sys
from dataclasses import dataclass
from pathlib import Path

import yaml

from govlib import Config, load_config, load_doc

HEADER_LINES = 30
FIELD_RE = r"^\s*(?:>\s*)?(?:[-*]\s*)?\**\s*(?:{names})\s*\**\s*[:：]\s*\**\s*(?P<value>.+)$"
STATUS_RE = re.compile(FIELD_RE.format(names="Status|状态"), re.IGNORECASE | re.MULTILINE)
VERSION_RE = re.compile(FIELD_RE.format(names="Version|版本"), re.IGNORECASE | re.MULTILINE)
VERSION_NUM_RE = re.compile(r"v?(\d+\.\d+(?:\.\d+)?)", re.IGNORECASE)
TITLE_RE = re.compile(r"^#\s+(.+?)\s*$", re.MULTILINE)

# Retirement words win wherever they appear ("APPROVED, later SUPERSEDED" is superseded).
RETIREMENT_KEYWORDS: list[tuple[str, str]] = [
    (r"SUPERSEDED|已被取代|已取代", "superseded"),
    (r"DEPRECATED|RETIRED|已废止|已退役", "deprecated"),
    (r"REJECTED|未采纳|已否决", "rejected"),
]
# Otherwise the keyword that appears FIRST decides, so prose after the status word
# ("ACTIVE — design locked, mostly implemented") does not override it.
STATUS_KEYWORDS: list[tuple[str, str]] = [
    (r"IMPLEMENTED|已实现", "implemented"),
    (r"DRAFT|草稿|草案|PROPOSED|提议", "draft"),
    (r"\bREVIEW(?:ING)?\b|READY FOR SIGN-?OFF|评审中|审阅中|待审", "review"),
    (r"FROZEN|LOCKED|冻结|定稿", "frozen"),
    (r"AUTHORITATIVE|APPROVED|ACCEPTED|AGREED|ACTIVE|LIVE|FINAL|BASELINE|ALIGNED|生效|权威"
     r"|已批准|已决策", "active"),
]
# Layer-specific re-mapping: in standards/specs a "frozen" document is simply in force;
# in designs an "approved / active" design is a locked one.
IN_FORCE_KINDS = {"standard", "adr", "spec", "implementation", "operations"}
DESIGN_KINDS = {"design"}
DOC_TYPE_HINTS: list[tuple[str, str]] = [
    (r"TSR", "tsr"),
    (r"Registry|Inventory|登记", "registry"),
    (r"Model", "model"),
    (r"Convention|Guidelines|约定", "convention"),
]


@dataclass
class Outcome:
    path: Path
    frontmatter: dict[str, object] | None
    problem: str | None


def map_status(raw: str, layer_kind: str) -> str | None:
    for pattern, status in RETIREMENT_KEYWORDS:
        if re.search(pattern, raw, re.IGNORECASE):
            return status
    hits = [(m.start(), status) for pattern, status in STATUS_KEYWORDS
            if (m := re.search(pattern, raw, re.IGNORECASE))]
    if not hits:
        return None
    status = min(hits)[1]
    if status == "frozen" and layer_kind in IN_FORCE_KINDS:
        return "active"
    if status == "active" and layer_kind in DESIGN_KINDS:
        return "frozen"
    return status


def last_commit_date(
    root: Path, path: Path, moves: dict[Path, Path] | None = None
) -> dt.date | None:
    """Last commit touching the file; a moved file is dated from its pre-move path, so a
    rename never counts as a substantive change."""
    seen: set[Path] = set()
    while moves and path in moves and path not in seen:
        seen.add(path)
        path = moves[path]
    out = subprocess.run(["git", "log", "-1", "--format=%cs", "--", str(path)], cwd=root,
                         capture_output=True, text=True, check=False).stdout.strip()
    return dt.date.fromisoformat(out) if out else None


def load_moves(root: Path, log: Path | None) -> dict[Path, Path]:
    """new path → old path, from a move_doc --log file (lines starting with # ignored)."""
    if log is None:
        return {}
    moves: dict[Path, Path] = {}
    for line in log.read_text(encoding="utf-8").splitlines():
        if not line.strip() or line.startswith("#"):
            continue
        parts = line.split("\t")
        if len(parts) >= 3:
            moves[(root / parts[2]).resolve()] = (root / parts[1]).resolve()
    return moves


def derive(cfg: Config, path: Path, owner: str, default_version: str,
           override: str | None = None, moves: dict[Path, Path] | None = None) -> Outcome:
    doc = load_doc(cfg, path)
    if doc is None or doc.layer is None:
        return Outcome(path, None, "not a governed document in a declared layer")
    if not doc.frontmatter_error:
        return Outcome(path, None, None)  # already has frontmatter
    head = "\n".join(doc.body.splitlines()[:HEADER_LINES])
    title_m = TITLE_RE.search(doc.body)
    if override:
        status, source = override, "override"
    else:
        status_m = STATUS_RE.search(head)
        if not status_m:
            return Outcome(path, None, "no Status/状态 field in the header")
        source = status_m["value"][:40]
        mapped = map_status(status_m["value"], doc.layer.kind)
        if mapped is None:
            return Outcome(path, None, f"status not recognised: {status_m['value'][:60]!r}")
        status = mapped
    if status not in doc.layer.statuses:
        return Outcome(path, None, f"status {status!r} (from {source!r}) is not "
                       f"allowed in {doc.layer.name}")
    if status == "implemented":
        return Outcome(path, None, "status 'implemented' needs folded_into (which standards / "
                       "specs were updated) — decide by hand")
    version_m = VERSION_RE.search(head)
    num = VERSION_NUM_RE.search(version_m["value"]) if version_m else None
    updated = last_commit_date(cfg.root, path.resolve(), moves)
    if updated is None:
        return Outcome(path, None, "file has no git history (cannot date it)")
    fm: dict[str, object] = {
        "title": title_m.group(1) if title_m else doc.stem,
        "status": status,
        "version": num.group(1) if num else default_version,
        "updated": updated,
        "owner": owner,
    }
    if doc.layer.naming == "numbered" and doc.naming_match is not None and not doc.is_appendix:
        fm["doc_type"] = next((t for pat, t in DOC_TYPE_HINTS if re.search(pat, doc.stem)), "spec")
    return Outcome(path, fm, None)


def render(fm: dict[str, object]) -> str:
    lines = ["---"]
    for key, value in fm.items():
        if key == "version":
            lines.append(f'version: "{value}"')
        elif isinstance(value, dt.date):
            lines.append(f"{key}: {value.isoformat()}")
        else:
            lines.append(yaml.safe_dump({key: value}, allow_unicode=True, width=1000).strip())
    lines.append("---")
    return "\n".join(lines) + "\n\n"


def main() -> int:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawTextHelpFormatter)
    ap.add_argument("paths", nargs="+", type=Path, help="files or directories")
    ap.add_argument("--owner", required=True)
    ap.add_argument("--default-version", default="1.0")
    ap.add_argument("--override", action="append", default=[], metavar="PATH=STATUS",
                    help="decided status for one file (repeatable); PATH relative to the repo")
    ap.add_argument("--moves", type=Path, help="move_doc --log file: date moved files from "
                    "their pre-move history")
    ap.add_argument("--dry-run", action="store_true")
    args = ap.parse_args()
    cfg = load_config()
    overrides: dict[Path, str] = {}
    for item in args.override:
        rel_path, _, status = item.rpartition("=")
        if status not in cfg.statuses:
            raise SystemExit(f"--override {item}: {status!r} is not in the status vocabulary")
        overrides[(cfg.root / rel_path).resolve()] = status
    moves = load_moves(cfg.root, (cfg.root / args.moves) if args.moves else None)
    files: list[Path] = []
    for p in args.paths:
        p = (cfg.root / p).resolve() if not p.is_absolute() else p
        files += sorted(p.rglob("*.md")) if p.is_dir() else [p]
    written, skipped = 0, []
    for f in files:
        if cfg.is_excluded(f):
            continue
        outcome = derive(cfg, f, args.owner, args.default_version, overrides.get(f.resolve()),
                         moves)
        if outcome.problem:
            skipped.append(outcome)
        elif outcome.frontmatter:
            if not args.dry_run:
                f.write_text(render(outcome.frontmatter) + f.read_text(encoding="utf-8"),
                             encoding="utf-8")
            written += 1
            print(f"  {'would add' if args.dry_run else 'added'} "
                  f"[{outcome.frontmatter['status']}] {f.relative_to(cfg.root)}")
    for o in skipped:
        print(f"  NEEDS DECISION {o.path.relative_to(cfg.root)}: {o.problem}")
    verb = "would add" if args.dry_run else "added"
    print(f"{verb} frontmatter to {written} document(s); {len(skipped)} need a decision")
    return 0


if __name__ == "__main__":
    sys.exit(main())
