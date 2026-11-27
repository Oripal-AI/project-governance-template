"""Shared loader for governance.yaml and the documents it governs.

Every governance tool goes through this module so that "what is a document,
what is its id, which layer is it in" has exactly one implementation.
"""

from __future__ import annotations

import fnmatch
import re
from dataclasses import dataclass, field
from pathlib import Path
from typing import Any

import yaml

CONFIG_FILE = "governance.yaml"


def find_root(start: Path) -> Path:
    """Nearest ancestor holding governance.yaml — the tools may live at any depth."""
    for candidate in (start, *start.parents):
        if (candidate / CONFIG_FILE).exists():
            return candidate
    raise SystemExit(f"{CONFIG_FILE} not found above {start}")


REPO_ROOT = find_root(Path(__file__).resolve().parent)

LANG_SUFFIX_RE = re.compile(r"^(?P<stem>.+)\.(?P<lang>[a-z]{2})\.md$")
NAMING_RES: dict[str, re.Pattern[str]] = {
    "numbered": re.compile(r"^(?P<series>\d)_(?P<num>\d{2})_(?P<slug>[A-Z][A-Za-z0-9_]*)$"),
    "adr": re.compile(r"^ADR-(?P<num>\d{4})_(?P<slug>[A-Z][A-Za-z0-9_]*)$"),
    "dated": re.compile(r"^(?P<date>\d{4}-\d{2}-\d{2})_(?P<slug>[A-Z][A-Za-z0-9_]*)$"),
    "slug": re.compile(r"^(?P<slug>[A-Z][A-Za-z0-9_]*)$"),
    "any": re.compile(r"^(?P<slug>.+)$"),
}
APPENDIX_SUFFIX = "_Appendix"
HEADING_RE = re.compile(r"^(#{1,6})\s+\S")
FENCE_RE = re.compile(r"^(```|~~~)")


@dataclass(frozen=True)
class Layer:
    name: str
    rank: int
    kind: str
    statuses: tuple[str, ...]
    bilingual: str
    naming: str
    max_lines: int | None
    appendix_max_lines: int | None


@dataclass
class Config:
    root: Path
    raw: dict[str, Any]
    primary: str
    secondary: str
    docs_root: Path
    statuses: dict[str, dict[str, str]]
    layers: dict[str, Layer]
    standard_series: dict[str, dict[str, str]]
    standard_doc_types: dict[str, dict[str, str]]
    generated: tuple[str, ...]
    worklog_retention_days: int
    agent_entry_file: str | None
    agent_entry_max_lines: int | None
    unsuffixed_primary: bool
    ignore: tuple[str, ...]

    @property
    def languages(self) -> tuple[str, str]:
        return (self.primary, self.secondary)

    def doc_filename(self, stem: str, lang: str) -> str:
        """Filename for one language file of a document."""
        if self.unsuffixed_primary and lang == self.primary:
            return f"{stem}.md"
        return f"{stem}.{lang}.md"

    def classify(self, path: Path) -> tuple[str, str] | None:
        """(stem, lang) for a governed filename, None when the name does not qualify."""
        m = LANG_SUFFIX_RE.match(path.name)
        if m and m["lang"] in self.languages:
            if self.unsuffixed_primary and m["lang"] == self.primary:
                return None  # primary files carry no suffix in this mode
            return m["stem"], m["lang"]
        if self.unsuffixed_primary and path.name.endswith(".md"):
            return path.name[: -len(".md")], self.primary
        return None

    def is_excluded(self, path: Path) -> bool:
        """Generated files and `ignore` globs (fnmatch; `*` also matches `/`)."""
        rel = path.relative_to(self.docs_root).as_posix()
        if path.parent == self.docs_root and path.name in self.generated:
            return True
        return any(fnmatch.fnmatchcase(rel, pat) for pat in self.ignore)

    def layer_for(self, path: Path) -> Layer | None:
        """Most specific layer whose directory contains `path`."""
        rel = path.relative_to(self.docs_root).parent.as_posix()
        best: Layer | None = None
        for name, layer in self.layers.items():
            if rel == name or rel.startswith(name + "/"):
                if best is None or len(name) > len(best.name):
                    best = layer
        return best


def load_config(root: Path = REPO_ROOT) -> Config:
    raw = yaml.safe_load((root / CONFIG_FILE).read_text(encoding="utf-8"))
    layers = {
        name: Layer(
            name=name,
            rank=int(spec["rank"]),
            kind=spec["kind"],
            statuses=tuple(spec["statuses"]),
            bilingual=spec.get("bilingual", "optional"),
            naming=spec["naming"],
            max_lines=spec.get("max_lines"),
            appendix_max_lines=spec.get("appendix_max_lines"),
        )
        for name, spec in raw["layers"].items()
    }
    return Config(
        root=root,
        raw=raw,
        primary=raw["languages"]["primary"],
        secondary=raw["languages"]["secondary"],
        docs_root=root / raw.get("docs_root", "docs"),
        statuses=raw["statuses"],
        layers=layers,
        standard_series={str(k): v for k, v in raw.get("standard_series", {}).items()},
        standard_doc_types=raw.get("standard_doc_types", {}),
        generated=tuple(raw.get("generated", [])),
        worklog_retention_days=int(raw.get("worklog_retention_days", 90)),
        agent_entry_file=(raw.get("agent_entry") or {}).get("file"),
        agent_entry_max_lines=(raw.get("agent_entry") or {}).get("max_lines"),
        unsuffixed_primary=bool(raw["languages"].get("unsuffixed_primary", False)),
        ignore=tuple(raw.get("ignore") or ()),
    )


@dataclass
class Doc:
    path: Path
    stem: str               # filename without `.<lang>.md`
    lang: str
    layer: Layer | None
    frontmatter: dict[str, Any]
    frontmatter_error: str | None
    body: str
    naming_match: re.Match[str] | None = None
    is_appendix: bool = False
    errors: list[str] = field(default_factory=list)

    @property
    def doc_id(self) -> str:
        """Stable id shared by both language files of one document."""
        m = self.naming_match
        if self.layer is not None and m is not None:
            if self.layer.naming == "numbered":
                return f"STD-{m['series']}_{m['num']}"
            if self.layer.naming == "adr":
                return f"ADR-{m['num']}"
        return self.stem

    @property
    def body_lines(self) -> int:
        return len(self.body.splitlines())

    def heading_levels(self) -> list[int]:
        levels: list[int] = []
        in_fence = False
        for line in self.body.splitlines():
            if FENCE_RE.match(line):
                in_fence = not in_fence
                continue
            if not in_fence:
                m = HEADING_RE.match(line)
                if m:
                    levels.append(len(m.group(1)))
        return levels


def split_frontmatter(text: str) -> tuple[dict[str, Any], str | None, str]:
    """Return (frontmatter, error, body). Frontmatter is a leading `---` YAML block."""
    if not text.startswith("---\n"):
        return {}, "missing frontmatter (file must start with a `---` YAML block)", text
    end = text.find("\n---\n", 4)
    if end == -1:
        return {}, "unterminated frontmatter (no closing `---`)", text
    try:
        data = yaml.safe_load(text[4:end]) or {}
    except yaml.YAMLError as exc:
        return {}, f"frontmatter is not valid YAML: {exc}", text[end + 5 :]
    if not isinstance(data, dict):
        return {}, "frontmatter must be a YAML mapping", text[end + 5 :]
    return data, None, text[end + 5 :]


def load_doc(cfg: Config, path: Path) -> Doc | None:
    """Parse one governed document; None for files outside the governed set."""
    named = cfg.classify(path)
    if named is None:
        return None
    stem, lang = named
    text = path.read_text(encoding="utf-8")
    fm, err, body = split_frontmatter(text)
    layer = cfg.layer_for(path)
    is_appendix = stem.endswith(APPENDIX_SUFFIX)
    naming_stem = stem[: -len(APPENDIX_SUFFIX)] if is_appendix else stem
    naming_match = NAMING_RES[layer.naming].match(naming_stem) if layer else None
    return Doc(
        path=path,
        stem=stem,
        lang=lang,
        layer=layer,
        frontmatter=fm,
        frontmatter_error=err,
        body=body,
        naming_match=naming_match,
        is_appendix=is_appendix,
    )


def iter_docs(cfg: Config) -> list[Doc]:
    """All governed documents under docs_root (generated files excluded)."""
    docs: list[Doc] = []
    for path in sorted(cfg.docs_root.rglob("*.md")):
        if cfg.is_excluded(path):
            continue
        doc = load_doc(cfg, path)
        if doc is not None:
            docs.append(doc)
    return docs


def stray_markdown(cfg: Config) -> list[Path]:
    """Markdown files under docs_root that are not governed documents."""
    out: list[Path] = []
    for path in sorted(cfg.docs_root.rglob("*.md")):
        if cfg.is_excluded(path):
            continue
        if cfg.classify(path) is None:
            out.append(path)
    return out


def group_pairs(docs: list[Doc]) -> dict[tuple[str, str], dict[str, Doc]]:
    """Group documents by (directory, stem) → {lang: Doc}."""
    pairs: dict[tuple[str, str], dict[str, Doc]] = {}
    for d in docs:
        pairs.setdefault((d.path.parent.as_posix(), d.stem), {})[d.lang] = d
    return pairs


def rel(cfg: Config, path: Path) -> str:
    return path.relative_to(cfg.root).as_posix()
