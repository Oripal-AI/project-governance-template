"""Scaffold a new governed document from templates/ — both languages where required.

The scaffold picks the next free number (standards: per series; ADRs:
global), never reusing a number held by an archived document, fills the
frontmatter, and writes `<name>.<lang>.md` files that pass docs-lint as-is.

    new_doc.py standard <Slug> --series 1 [--doc-type spec|tsr|model|convention|registry]
    new_doc.py adr <Slug>
    new_doc.py spec <Slug>
    new_doc.py impl <Module>            # contract summary (03_Implementation)
    new_doc.py impl-appendix <Module>   # reference appendix for an existing impl doc
    new_doc.py runbook <Slug>
    new_doc.py design <Slug> [--both]   # dated; primary language only unless --both
    new_doc.py worklog <Slug> [--both]
    new_doc.py handoff <Slug> [--both]
"""

from __future__ import annotations

import argparse
import datetime as dt
import re
import sys
from dataclasses import dataclass
from pathlib import Path

from govlib import Config, iter_docs, load_config

SLUG_RE = re.compile(r"^[A-Z][A-Za-z0-9_]*$")


@dataclass(frozen=True)
class Kind:
    layer: str
    template: str


KINDS: dict[str, Kind] = {
    "standard": Kind("01_Standards", "standard"),
    "adr": Kind("01_Standards/ADR", "adr"),
    "spec": Kind("02_Specs", "standard"),
    "impl": Kind("03_Implementation", "module-spec"),
    "impl-appendix": Kind("03_Implementation", "module-spec-appendix"),
    "runbook": Kind("04_Operations", "runbook"),
    "design": Kind("05_Design", "design"),
    "worklog": Kind("00_Worklog", "worklog"),
    "handoff": Kind("00_Worklog", "handoff"),
}
TEMPLATE_BY_DOC_TYPE = {"tsr": "tsr", "registry": "registry"}


def taken_ids(cfg: Config) -> set[str]:
    ids: set[str] = set()
    for d in iter_docs(cfg):
        ids.add(d.doc_id)
        former = d.frontmatter.get("former_id")
        if isinstance(former, str):
            ids.add(former)
    return ids


def next_standard(cfg: Config, series: str) -> str:
    taken = taken_ids(cfg)
    for n in range(100):
        if f"STD-{series}_{n:02d}" not in taken:
            return f"{n:02d}"
    raise SystemExit(f"series {series} is full (00-99)")


def next_adr(cfg: Config) -> str:
    taken = taken_ids(cfg)
    n = 1
    while f"ADR-{n:04d}" in taken:
        n += 1
    return f"{n:04d}"


def render(template: str, values: dict[str, str]) -> str:
    out: list[str] = []
    for line in template.splitlines(keepends=True):
        if "{{DOC_TYPE}}" in line and not values.get("DOC_TYPE"):
            continue
        for key, val in values.items():
            line = line.replace("{{" + key + "}}", val)
        out.append(line)
    return "".join(out)


def scaffold(cfg: Config, kind_name: str, slug: str, *, series: str | None = None,
             doc_type: str | None = None, owner: str = "<owner>", both: bool = False,
             today: dt.date | None = None) -> list[Path]:
    if not SLUG_RE.match(slug):
        raise SystemExit(f"slug {slug!r} must be PascalCase_or_Snake (start with a capital)")
    kind = KINDS[kind_name]
    layer = cfg.layers[kind.layer]
    today = today or dt.date.today()
    template = kind.template
    values = {"DATE": today.isoformat(), "OWNER": owner, "PROJECT": cfg.raw.get("project", ""),
              "DOC_TYPE": ""}

    if kind_name == "standard":
        if series not in cfg.standard_series:
            raise SystemExit(f"--series must be one of {', '.join(cfg.standard_series)}")
        doc_type = doc_type or "spec"
        if doc_type not in cfg.standard_doc_types:
            raise SystemExit(f"--doc-type must be one of {', '.join(cfg.standard_doc_types)}")
        num = next_standard(cfg, series)
        stem, values["ID"], values["DOC_TYPE"] = f"{series}_{num}_{slug}", f"STD-{series}_{num}", \
            doc_type
        template = TEMPLATE_BY_DOC_TYPE.get(doc_type, template)
    elif kind_name == "adr":
        num = next_adr(cfg)
        stem, values["ID"] = f"ADR-{num}_{slug}", f"ADR-{num}"
    elif kind_name in ("design", "worklog", "handoff"):
        stem = values["ID"] = f"{today.isoformat()}_{slug}"
    elif kind_name == "impl-appendix":
        main = cfg.docs_root / kind.layer / cfg.doc_filename(slug, cfg.primary)
        if not main.exists():
            raise SystemExit(f"main document {main.name} does not exist; create it with `impl`")
        stem, values["ID"], values["MAIN_ID"] = f"{slug}_Appendix", f"{slug}_Appendix", slug
    else:
        stem = values["ID"] = slug

    langs = list(cfg.languages) if (layer.bilingual == "required" or both) else [cfg.primary]
    written: list[Path] = []
    for lang in langs:
        tpl = cfg.root / "templates" / f"{template}.{lang}.md"
        target = cfg.docs_root / kind.layer / cfg.doc_filename(stem, lang)
        if target.exists():
            raise SystemExit(f"{target} already exists")
        values["TITLE"] = slug.replace("_", " ")
        target.parent.mkdir(parents=True, exist_ok=True)
        target.write_text(render(tpl.read_text(encoding="utf-8"), values), encoding="utf-8")
        written.append(target)
    return written


def main() -> int:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawTextHelpFormatter)
    ap.add_argument("kind", choices=sorted(KINDS))
    ap.add_argument("slug")
    ap.add_argument("--series")
    ap.add_argument("--doc-type")
    ap.add_argument("--owner", default="<owner>")
    ap.add_argument("--both", action="store_true", help="also create the secondary language file")
    args = ap.parse_args()
    cfg = load_config()
    for path in scaffold(cfg, args.kind, args.slug, series=args.series, doc_type=args.doc_type,
                         owner=args.owner, both=args.both):
        print(f"created {path.relative_to(cfg.root).as_posix()}")
    print("next: fill in the sections, then `make docs-index docs-check`")
    return 0


if __name__ == "__main__":
    sys.exit(main())
