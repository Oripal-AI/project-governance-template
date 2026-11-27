from __future__ import annotations

import datetime as dt
from pathlib import Path

import pytest

from conftest import write_doc, write_pair
from docs_index import render
from docs_lint import Linter
from govlib import load_config
from new_doc import KINDS, scaffold

TODAY = dt.date(2026, 11, 26)


def lint_errors(repo: Path) -> list[str]:
    return [f.render() for f in Linter(load_config(repo), today=TODAY).run() if not f.warning]


# ── docs_index ────────────────────────────────────────────────────────────


def test_index_lists_layers_by_rank_with_localised_status(repo: Path) -> None:
    write_pair(repo, "01_Standards/0_00_Charter", doc_type="spec", title="宪章")
    write_doc(repo, "05_Design/2026-11-01_Idea.zh.md", status="draft", title="想法")
    cfg = load_config(repo)
    zh, en = render(cfg, "zh"), render(cfg, "en")
    assert zh.index("## 01_Standards") < zh.index("## 05_Design") < zh.index("## 00_Worklog")
    assert "| STD-0_00 | [宪章](01_Standards/0_00_Charter.zh.md) | 生效 |" in zh
    # the English index falls back to the primary file and says so
    assert "[想法 (zh only)](05_Design/2026-11-01_Idea.zh.md) | Draft |" in en


def test_index_is_deterministic(repo: Path) -> None:
    write_pair(repo, "02_Specs/Foo")
    cfg = load_config(repo)
    assert render(cfg, "zh") == render(cfg, "zh")


def test_index_lists_size_exceptions(repo: Path) -> None:
    write_pair(repo, "02_Specs/Foo", size_exception="generated table")
    assert "**Foo** — generated table" in render(load_config(repo), "en")


# ── new_doc ───────────────────────────────────────────────────────────────


@pytest.mark.parametrize("doc_type", ["spec", "tsr", "model", "convention", "registry"])
def test_scaffolded_standard_passes_lint(repo: Path, doc_type: str) -> None:
    paths = scaffold(load_config(repo), "standard", "Foo", series="1", doc_type=doc_type,
                     today=TODAY)
    assert [p.name for p in paths] == ["1_00_Foo.zh.md", "1_00_Foo.en.md"]
    assert lint_errors(repo) == []


@pytest.mark.parametrize("kind", ["adr", "spec", "impl", "runbook", "design", "worklog", "handoff"])
def test_every_scaffold_passes_lint(repo: Path, kind: str) -> None:
    scaffold(load_config(repo), kind, "Foo", both=True, today=TODAY)
    assert lint_errors(repo) == []


def test_appendix_scaffold_needs_main_doc_and_passes_lint(repo: Path) -> None:
    with pytest.raises(SystemExit):
        scaffold(load_config(repo), "impl-appendix", "Foo", today=TODAY)
    scaffold(load_config(repo), "impl", "Foo", today=TODAY)
    scaffold(load_config(repo), "impl-appendix", "Foo", today=TODAY)
    assert lint_errors(repo) == []


def test_optional_bilingual_layers_get_primary_only_by_default(repo: Path) -> None:
    paths = scaffold(load_config(repo), "design", "Foo", today=TODAY)
    assert [p.name for p in paths] == ["2026-11-26_Foo.zh.md"]


def test_numbering_skips_live_and_archived_numbers(repo: Path) -> None:
    write_pair(repo, "01_Standards/2_00_Live", doc_type="spec")
    write_pair(repo, "90_Archive/2_01_Old", status="deprecated", former_id="STD-2_01")
    paths = scaffold(load_config(repo), "standard", "Next", series="2", today=TODAY)
    assert paths[0].name == "2_02_Next.zh.md"


def test_adr_numbering(repo: Path) -> None:
    scaffold(load_config(repo), "adr", "First", today=TODAY)
    paths = scaffold(load_config(repo), "adr", "Second", today=TODAY)
    assert paths[0].name == "ADR-0002_Second.zh.md"


def test_bad_slug_and_series_are_rejected(repo: Path) -> None:
    with pytest.raises(SystemExit):
        scaffold(load_config(repo), "spec", "lower_case", today=TODAY)
    with pytest.raises(SystemExit):
        scaffold(load_config(repo), "standard", "Foo", series="9", today=TODAY)


def test_every_kind_has_both_language_templates(repo: Path) -> None:
    templates = {p.name for p in (repo / "templates").glob("*.md")}
    needed = {k.template for k in KINDS.values()} | {"tsr", "registry"}
    for name in needed:
        assert {f"{name}.zh.md", f"{name}.en.md"} <= templates


def test_scaffold_in_unsuffixed_mode_writes_plain_primary(repo: Path) -> None:
    import yaml

    path = repo / "governance.yaml"
    data = yaml.safe_load(path.read_text(encoding="utf-8"))
    data["languages"]["unsuffixed_primary"] = True
    path.write_text(yaml.safe_dump(data, allow_unicode=True), encoding="utf-8")
    paths = scaffold(load_config(repo), "spec", "Foo", today=TODAY)
    assert [p.name for p in paths] == ["Foo.md", "Foo.en.md"]
    assert lint_errors(repo) == []
