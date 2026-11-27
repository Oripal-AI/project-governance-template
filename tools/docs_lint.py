"""Documentation governance lint — enforces the charter mechanically.

Every check maps to a rule in rules.yaml; the rule id is printed on each
finding as `<path>:<line>: <RULE_ID>: <message>` so scripts/lint_baseline.py
can ratchet a legacy backlog if a project adopts the charter mid-flight.

Exit code: 1 if any error, 0 otherwise (warnings never fail).
"""

from __future__ import annotations

import datetime as dt
import re
import sys
from collections import defaultdict
from dataclasses import dataclass
from pathlib import Path

from govlib import Config, Doc, group_pairs, iter_docs, load_config, rel, stray_markdown

REQUIRED_FIELDS = ("title", "status", "version", "updated", "owner")
VERSION_RE = re.compile(r"^\d+\.\d+(\.\d+)?$")
DOC_ID_REF_RE = re.compile(r"\b(STD-\d_\d{2}|ADR-\d{4})\b")
LINK_RE = re.compile(r"\[[^\]]*\]\(([^)\s]+)(?:\s+\"[^\"]*\")?\)")
FENCE_RE = re.compile(r"^(```|~~~)")
REF_LAYERS_RANK_MAX = 3  # folded_into must point at standards / specs / implementation / operations


@dataclass(frozen=True)
class Finding:
    path: str
    line: int
    rule: str
    message: str
    warning: bool = False

    def render(self) -> str:
        level = "warning " if self.warning else ""
        return f"{self.path}:{self.line}: {level}{self.rule}: {self.message}"


class Linter:
    def __init__(self, cfg: Config, today: dt.date | None = None) -> None:
        self.cfg = cfg
        self.today = today or dt.date.today()
        self.findings: list[Finding] = []

    # ── helpers ─────────────────────────────────────────────────────────
    def err(self, path: Path, rule: str, msg: str, line: int = 1) -> None:
        self.findings.append(Finding(rel(self.cfg, path), line, rule, msg))

    def warn(self, path: Path, rule: str, msg: str, line: int = 1) -> None:
        self.findings.append(Finding(rel(self.cfg, path), line, rule, msg, warning=True))

    # ── entry point ─────────────────────────────────────────────────────
    def run(self) -> list[Finding]:
        for path in stray_markdown(self.cfg):
            self.err(path, "DOC_STRAY_FILE",
                     f"markdown under {self.cfg.docs_root.name}/ must be named "
                     f"{self.cfg.doc_filename('<name>', self.cfg.primary)} or "
                     f"{self.cfg.doc_filename('<name>', self.cfg.secondary)}")
        docs = iter_docs(self.cfg)
        ids = self._id_map(docs)
        for doc in docs:
            self._check_doc(doc)
        self._check_numbering(docs)
        self._check_pairs(docs)
        for doc in docs:
            self._check_lifecycle(doc, ids)
            self._check_links(doc)
        self._check_agent_entry(ids)
        return self.findings

    def _id_map(self, docs: list[Doc]) -> dict[str, Doc]:
        ids: dict[str, Doc] = {}
        for d in docs:
            ids.setdefault(d.doc_id, d)
            former = d.frontmatter.get("former_id")
            if isinstance(former, str):
                ids.setdefault(former, d)
        return ids

    # ── per-document checks ─────────────────────────────────────────────
    def _check_doc(self, doc: Doc) -> None:
        p, fm = doc.path, doc.frontmatter
        # A frontmatter error is reported once; the checks that do not depend on frontmatter
        # (layer, naming, size, links, numbering) still run, so adding frontmatter later never
        # surfaces "new" violations that were merely hidden behind it.
        if doc.frontmatter_error:
            self.err(p, "DOC_FRONTMATTER", doc.frontmatter_error)
        missing = [f for f in REQUIRED_FIELDS if not fm.get(f)]
        if missing and not doc.frontmatter_error:
            self.err(p, "DOC_FRONTMATTER", f"missing required field(s): {', '.join(missing)}")
        if fm.get("version") and not VERSION_RE.match(str(fm["version"])):
            self.err(p, "DOC_FRONTMATTER", f"version {fm['version']!r} must look like 1.0 or 1.0.0")
        if fm.get("updated") and not isinstance(fm["updated"], dt.date):
            self.err(p, "DOC_FRONTMATTER", "updated must be a YYYY-MM-DD date")

        if doc.layer is None:
            self.err(p, "DOC_LAYER",
                     f"not inside a governed layer ({', '.join(self.cfg.layers)})")
            return
        layer = doc.layer

        if doc.naming_match is None:
            self.err(p, "DOC_NAMING", f"filename does not follow `{layer.naming}` naming "
                     f"for {layer.name} (see charter §4)")
        status = fm.get("status")
        if status and status not in self.cfg.statuses:
            self.err(p, "DOC_STATUS", f"status {status!r} is not in the closed vocabulary "
                     f"({', '.join(self.cfg.statuses)})")
        elif status and status not in layer.statuses:
            self.err(p, "DOC_STATUS", f"status {status!r} is not allowed in {layer.name} "
                     f"(allowed: {', '.join(layer.statuses)})")

        if (layer.naming == "numbered" and doc.naming_match is not None and not doc.is_appendix
                and not doc.frontmatter_error):
            series = doc.naming_match["series"]
            if series not in self.cfg.standard_series:
                self.err(p, "DOC_TYPE", f"series {series} is not declared in standard_series")
            doc_type = fm.get("doc_type")
            if doc_type not in self.cfg.standard_doc_types:
                self.err(p, "DOC_TYPE", f"doc_type {doc_type!r} must be one of "
                         f"{', '.join(self.cfg.standard_doc_types)}")

        self._check_size(doc)
        self._check_retention(doc)

    def _check_size(self, doc: Doc) -> None:
        layer = doc.layer
        assert layer is not None
        if doc.is_appendix:
            if layer.appendix_max_lines is None:
                self.err(doc.path, "DOC_LIFECYCLE",
                         f"appendices are not allowed in {layer.name}")
                return
            budget = layer.appendix_max_lines
        else:
            budget = layer.max_lines
        if budget is None or doc.body_lines <= budget:
            return
        exception = doc.frontmatter.get("size_exception")
        if isinstance(exception, str) and exception.strip():
            return
        self.err(doc.path, "DOC_SIZE",
                 f"{doc.body_lines} lines exceeds the {layer.name} budget of {budget}; split "
                 f"the reference material into an appendix, or set `size_exception: <reason>`")

    def _check_retention(self, doc: Doc) -> None:
        layer = doc.layer
        assert layer is not None
        if layer.kind != "worklog" or doc.naming_match is None:
            return
        try:
            day = dt.date.fromisoformat(doc.naming_match["date"])
        except (IndexError, ValueError):
            return
        age = (self.today - day).days
        if age > self.cfg.worklog_retention_days:
            self.warn(doc.path, "DOC_RETENTION",
                      f"{age} days old; roll it into a monthly summary under 90_Archive "
                      f"(retention {self.cfg.worklog_retention_days} days)")

    # ── cross-document checks ───────────────────────────────────────────
    def _check_numbering(self, docs: list[Doc]) -> None:
        """One number = one document, forever: no collisions, no reuse after archiving."""
        live: dict[str, set[str]] = defaultdict(set)
        retired: set[str] = set()
        for d in docs:
            if d.layer is None:
                continue
            if d.layer.kind == "archive":
                former = d.frontmatter.get("former_id")
                if isinstance(former, str):
                    retired.add(former)
            elif d.layer.naming in ("numbered", "adr") and d.naming_match and not d.is_appendix:
                live[d.doc_id].add(d.stem)
        for d in docs:
            if d.layer is None or d.layer.kind == "archive" or d.is_appendix:
                continue
            if len(live.get(d.doc_id, ())) > 1:
                others = sorted(live[d.doc_id] - {d.stem})
                self.err(d.path, "DOC_NUMBER_COLLISION",
                         f"{d.doc_id} is also used by {', '.join(others)}; one number, one doc")
            if d.doc_id in retired:
                self.err(d.path, "DOC_NUMBER_COLLISION",
                         f"{d.doc_id} belongs to an archived document; numbers are never reused")

    def _check_pairs(self, docs: list[Doc]) -> None:
        primary, secondary = self.cfg.primary, self.cfg.secondary
        for (_, stem), langs in group_pairs(docs).items():
            any_doc = next(iter(langs.values()))
            layer = any_doc.layer
            if layer is None:
                continue
            if secondary in langs and primary not in langs:
                self.err(langs[secondary].path, "DOC_BILINGUAL_MISSING",
                         f"translation without its {primary} original "
                         f"({self.cfg.doc_filename(stem, primary)})")
                continue
            if primary in langs and secondary not in langs:
                if layer.bilingual == "required":
                    self.err(langs[primary].path, "DOC_BILINGUAL_MISSING",
                             f"{layer.name} is bilingual: add "
                             f"{self.cfg.doc_filename(stem, secondary)}")
                continue
            p, s = langs[primary], langs[secondary]
            if p.frontmatter_error or s.frontmatter_error:
                continue
            for key in ("status", "version"):
                if str(p.frontmatter.get(key)) != str(s.frontmatter.get(key)):
                    self.err(s.path, "DOC_TRANSLATION_STALE",
                             f"{key} {s.frontmatter.get(key)!r} differs from the {primary} "
                             f"original ({p.frontmatter.get(key)!r}); update the translation")
            if p.heading_levels() != s.heading_levels():
                self.err(s.path, "DOC_TRANSLATION_STALE",
                         "heading structure differs from the original; sections must align "
                         "one-to-one")

    def _check_lifecycle(self, doc: Doc, ids: dict[str, Doc]) -> None:
        fm, p = doc.frontmatter, doc.path
        if doc.frontmatter_error or doc.layer is None:
            return
        status = fm.get("status")

        def resolve(field: str, ref: object) -> Doc | None:
            if not isinstance(ref, str) or ref not in ids:
                self.err(p, "DOC_LIFECYCLE", f"{field}: {ref!r} does not resolve to a document id")
                return None
            return ids[ref]

        if status == "superseded":
            if not fm.get("superseded_by"):
                self.err(p, "DOC_LIFECYCLE", "superseded documents must set superseded_by")
            else:
                resolve("superseded_by", fm["superseded_by"])
        for ref in fm.get("supersedes") or []:
            resolve("supersedes", ref)
        if status == "implemented":
            targets = fm.get("folded_into") or []
            if not targets:
                self.err(p, "DOC_LIFECYCLE", "implemented designs must list folded_into: the "
                         "standards / specs / implementation docs updated from this design")
            for ref in targets:
                target = resolve("folded_into", ref)
                if target and target.layer and target.layer.rank > REF_LAYERS_RANK_MAX:
                    self.err(p, "DOC_LIFECYCLE",
                             f"folded_into {ref} is in {target.layer.name}; it must be a "
                             "standard, spec, implementation or operations doc")
        if doc.is_appendix:
            main = fm.get("appendix_of")
            expected = doc.stem[: -len("_Appendix")]
            if main != expected:
                self.err(p, "DOC_LIFECYCLE", f"appendix_of must be {expected!r} (the contract "
                         "summary this appendix extends)")
            elif main not in ids:
                self.err(p, "DOC_LIFECYCLE", f"appendix_of {main!r}: main document missing")

    def _check_agent_entry(self, ids: dict[str, Doc]) -> None:
        """CLAUDE.md is an index into the standards: short, and every id it cites exists."""
        name = self.cfg.agent_entry_file
        if not name:
            return
        path = self.cfg.root / name
        if not path.exists():
            return
        lines = path.read_text(encoding="utf-8").splitlines()
        limit = self.cfg.agent_entry_max_lines
        if limit is not None and len(lines) > limit:
            self.err(path, "DOC_AGENT_ENTRY",
                     f"{len(lines)} lines exceeds {limit}; keep {name} an index — move rules "
                     "into standards and cite their ids")
        for i, line in enumerate(lines, start=1):
            for ref in DOC_ID_REF_RE.findall(line):
                if ref not in ids:
                    self.err(path, "DOC_AGENT_ENTRY", f"cites {ref}, which does not exist",
                             line=i)

    def _check_links(self, doc: Doc) -> None:
        in_fence = False
        offset = len(doc.path.read_text(encoding="utf-8").splitlines()) - doc.body_lines
        for i, line in enumerate(doc.body.splitlines(), start=1):
            if FENCE_RE.match(line):
                in_fence = not in_fence
                continue
            if in_fence:
                continue
            for target in LINK_RE.findall(line):
                if "://" in target or target.startswith(("mailto:", "#")):
                    continue
                path_part = target.split("#", 1)[0]
                if not path_part:
                    continue
                resolved = (doc.path.parent / path_part).resolve()
                if not resolved.is_relative_to(self.cfg.root.resolve()):
                    # Outside the repository it may exist on the author's machine and nowhere
                    # else; the result must not depend on where the lint runs.
                    self.err(doc.path, "DOC_LINK", f"link points outside the repository: {target}",
                             line=i + offset)
                elif not resolved.exists():
                    self.err(doc.path, "DOC_LINK", f"broken relative link: {target}",
                             line=i + offset)


def main() -> int:
    cfg = load_config()
    findings = Linter(cfg).run()
    for f in sorted(findings, key=lambda f: (f.path, f.line, f.rule)):
        print(f.render())
    errors = [f for f in findings if not f.warning]
    warnings = len(findings) - len(errors)
    if errors:
        print(f"✗ docs-lint: {len(errors)} error(s), {warnings} warning(s)")
        return 1
    print(f"✓ docs-lint: clean ({warnings} warning(s))")
    return 0


if __name__ == "__main__":
    sys.exit(main())
