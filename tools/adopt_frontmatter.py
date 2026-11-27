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

# Ordered (first match wins): keyword regex → closed status. Retirement words come
# first so "APPROVED, later SUPERSEDED" reads as superseded.
STATUS_KEYWORDS: list[tuple[str, str]] = [
    (r"SUPERSEDED|已被取代|已取代", "superseded"),
    (r"DEPRECATED|RETIRED|已废止|已退役", "deprecated"),
    (r"REJECTED|未采纳|否决", "rejected"),
    (r"IMPLEMENTED|已实现|已落地", "implemented"),
    (r"DRAFT|草稿|草案|PROPOSED|提议", "draft"),
    (r"IN[ _-]?REVIEW|REVIEWING|评审中|审阅中", "review"),
    (r"FROZEN|LOCKED|冻结|定稿", "frozen"),
    (r"AUTHORITATIVE|APPROVED|ACTIVE|LIVE|FINAL|BASELINE|生效|权威|已批准", "active"),
]
# Layer-specific re-mapping: in standards/specs a "frozen" document is simply in force.
IN_FORCE_KINDS = {"standard", "adr", "spec", "implementation", "operations"}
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
    for pattern, status in STATUS_KEYWORDS:
        if re.search(pattern, raw, re.IGNORECASE):
            if status == "frozen" and layer_kind in IN_FORCE_KINDS:
                return "active"
            return status
    return None


def last_commit_date(root: Path, path: Path) -> dt.date | None:
    out = subprocess.run(["git", "log", "-1", "--format=%cs", "--", str(path)], cwd=root,
                         capture_output=True, text=True, check=False).stdout.strip()
    return dt.date.fromisoformat(out) if out else None


def derive(cfg: Config, path: Path, owner: str, default_version: str) -> Outcome:
    doc = load_doc(cfg, path)
    if doc is None or doc.layer is None:
        return Outcome(path, None, "not a governed document in a declared layer")
    if not doc.frontmatter_error:
        return Outcome(path, None, None)  # already has frontmatter
    head = "\n".join(doc.body.splitlines()[:HEADER_LINES])
    title_m = TITLE_RE.search(doc.body)
    status_m = STATUS_RE.search(head)
    if not status_m:
        return Outcome(path, None, "no Status/状态 field in the header")
    status = map_status(status_m["value"], doc.layer.kind)
    if status is None:
        return Outcome(path, None, f"status not recognised: {status_m['value'][:60]!r}")
    if status not in doc.layer.statuses:
        return Outcome(path, None, f"status {status!r} (from {status_m['value'][:40]!r}) is not "
                       f"allowed in {doc.layer.name}")
    if status == "implemented":
        return Outcome(path, None, "status 'implemented' needs folded_into (which standards / "
                       "specs were updated) — decide by hand")
    version_m = VERSION_RE.search(head)
    num = VERSION_NUM_RE.search(version_m["value"]) if version_m else None
    updated = last_commit_date(cfg.root, path)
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
    ap.add_argument("--dry-run", action="store_true")
    args = ap.parse_args()
    cfg = load_config()
    files: list[Path] = []
    for p in args.paths:
        p = (cfg.root / p).resolve() if not p.is_absolute() else p
        files += sorted(p.rglob("*.md")) if p.is_dir() else [p]
    written, skipped = 0, []
    for f in files:
        if cfg.is_excluded(f):
            continue
        outcome = derive(cfg, f, args.owner, args.default_version)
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
