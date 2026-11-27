from __future__ import annotations

import datetime as dt
from pathlib import Path

from conftest import write_doc, write_pair
from docs_lint import Finding, Linter
from govlib import load_config


def lint(repo: Path, today: dt.date | None = None) -> list[Finding]:
    return Linter(load_config(repo), today=today or dt.date(2026, 11, 26)).run()


def errors(repo: Path, **kw: object) -> list[tuple[str, str]]:
    return [(f.rule, f.path) for f in lint(repo, **kw) if not f.warning]  # type: ignore[arg-type]


def rules(repo: Path) -> set[str]:
    return {r for r, _ in errors(repo)}


def test_valid_standard_pair_is_clean(repo: Path) -> None:
    write_pair(repo, "01_Standards/1_00_Foo", doc_type="spec")
    assert errors(repo) == []


def test_stray_markdown_is_flagged(repo: Path) -> None:
    (repo / "docs" / "notes.md").write_text("# hi\n", encoding="utf-8")
    assert rules(repo) == {"DOC_STRAY_FILE"}


def test_missing_frontmatter_and_fields(repo: Path) -> None:
    p = repo / "docs" / "02_Specs"
    p.mkdir(parents=True)
    (p / "Foo.zh.md").write_text("# no frontmatter\n", encoding="utf-8")
    (p / "Foo.en.md").write_text("# no frontmatter\n", encoding="utf-8")
    assert "DOC_FRONTMATTER" in rules(repo)
    write_pair(repo, "02_Specs/Bar", owner=None)
    found = [f for f in lint(repo) if "Bar" in f.path and f.rule == "DOC_FRONTMATTER"]
    assert found and "owner" in found[0].message


def test_unquoted_version_that_yaml_turns_into_float_still_validates(repo: Path) -> None:
    write_pair(repo, "02_Specs/Foo", version=1.2)
    assert errors(repo) == []


def test_document_outside_layers(repo: Path) -> None:
    write_pair(repo, "07_Random/Foo")
    assert rules(repo) == {"DOC_LAYER"}


def test_naming_per_layer(repo: Path) -> None:
    write_pair(repo, "01_Standards/Foo_Without_Number", doc_type="spec")
    write_pair(repo, "05_Design/Missing_Date", status="draft")
    assert rules(repo) == {"DOC_NAMING"}


def test_status_outside_vocabulary_and_layer(repo: Path) -> None:
    write_pair(repo, "02_Specs/Foo", status="APPROVED")
    write_pair(repo, "03_Implementation/Bar", status="frozen")
    found = {(f.rule, Path(f.path).stem.split(".")[0]) for f in lint(repo)}
    assert ("DOC_STATUS", "Foo") in found and ("DOC_STATUS", "Bar") in found


def test_numbered_standard_needs_doc_type_and_series(repo: Path) -> None:
    write_pair(repo, "01_Standards/1_00_Foo")
    write_pair(repo, "01_Standards/8_00_Bar", doc_type="spec")
    msgs = [f.message for f in lint(repo) if f.rule == "DOC_TYPE"]
    assert any("doc_type" in m for m in msgs) and any("series 8" in m for m in msgs)


def test_number_collision(repo: Path) -> None:
    write_pair(repo, "01_Standards/1_03_Foo", doc_type="spec")
    write_pair(repo, "01_Standards/1_03_Bar", doc_type="spec")
    assert "DOC_NUMBER_COLLISION" in rules(repo)


def test_archived_number_is_never_reused(repo: Path) -> None:
    write_pair(repo, "01_Standards/1_03_New", doc_type="spec")
    write_pair(repo, "90_Archive/1_03_Old", status="deprecated", former_id="STD-1_03")
    found = [f for f in lint(repo) if f.rule == "DOC_NUMBER_COLLISION"]
    assert found and "never reused" in found[0].message


def test_bilingual_required_layer_needs_both_files(repo: Path) -> None:
    write_doc(repo, "02_Specs/Foo.zh.md")
    assert rules(repo) == {"DOC_BILINGUAL_MISSING"}


def test_bilingual_optional_layer_accepts_primary_only(repo: Path) -> None:
    write_doc(repo, "05_Design/2026-11-26_Foo.zh.md", status="draft")
    assert errors(repo) == []


def test_translation_without_original(repo: Path) -> None:
    write_doc(repo, "05_Design/2026-11-26_Foo.en.md", status="draft")
    assert rules(repo) == {"DOC_BILINGUAL_MISSING"}


def test_translation_version_and_status_must_match(repo: Path) -> None:
    write_doc(repo, "02_Specs/Foo.zh.md", version="1.1")
    write_doc(repo, "02_Specs/Foo.en.md", version="1.0")
    found = [f for f in lint(repo) if f.rule == "DOC_TRANSLATION_STALE"]
    assert len(found) == 1 and found[0].path.endswith("Foo.en.md")


def test_translation_heading_structure_must_align(repo: Path) -> None:
    write_doc(repo, "02_Specs/Foo.zh.md", "# A\n\n## B\n\n## C\n")
    write_doc(repo, "02_Specs/Foo.en.md", "# A\n\n## B\n")
    assert rules(repo) == {"DOC_TRANSLATION_STALE"}


def test_headings_inside_code_fences_are_ignored(repo: Path) -> None:
    write_doc(repo, "02_Specs/Foo.zh.md", "# A\n\n```bash\n# comment\n```\n")
    write_doc(repo, "02_Specs/Foo.en.md", "# A\n")
    assert errors(repo) == []


def test_size_budget_and_exception(repo: Path) -> None:
    long_body = "# A\n" + "line\n" * 400
    write_pair(repo, "03_Implementation/Foo", long_body)
    assert rules(repo) == {"DOC_SIZE"}
    write_pair(repo, "03_Implementation/Bar", long_body, size_exception="generated API table")
    assert {(r, Path(p).name.split(".")[0]) for r, p in errors(repo)} == {("DOC_SIZE", "Foo")}


def test_appendix_rules(repo: Path) -> None:
    write_pair(repo, "03_Implementation/Foo")
    write_pair(repo, "03_Implementation/Foo_Appendix", "# A\n" + "x\n" * 1000, appendix_of="Foo")
    assert errors(repo) == []
    write_pair(repo, "03_Implementation/Bar_Appendix", appendix_of="Bar")
    assert "DOC_LIFECYCLE" in rules(repo)


def test_superseded_needs_resolvable_successor(repo: Path) -> None:
    write_pair(repo, "90_Archive/1_02_Old", status="superseded")
    assert rules(repo) == {"DOC_LIFECYCLE"}


def test_superseded_chain_resolves(repo: Path) -> None:
    write_pair(repo, "01_Standards/1_05_New", doc_type="spec", supersedes=["STD-1_02"])
    write_pair(repo, "90_Archive/1_02_Old", status="superseded", superseded_by="STD-1_05",
               former_id="STD-1_02")
    assert errors(repo) == []


def test_implemented_design_must_fold_into_specs(repo: Path) -> None:
    write_doc(repo, "05_Design/2026-11-01_Foo.zh.md", status="implemented")
    assert rules(repo) == {"DOC_LIFECYCLE"}


def test_implemented_design_cannot_fold_into_another_design(repo: Path) -> None:
    write_doc(repo, "05_Design/2026-11-01_Other.zh.md", status="draft")
    write_doc(repo, "05_Design/2026-11-02_Foo.zh.md", status="implemented",
              folded_into=["2026-11-01_Other"])
    found = [f for f in lint(repo) if f.rule == "DOC_LIFECYCLE"]
    assert found and "05_Design" in found[0].message


def test_implemented_design_folded_into_spec_is_clean(repo: Path) -> None:
    write_pair(repo, "02_Specs/Foo")
    write_doc(repo, "05_Design/2026-11-02_Foo_Design.zh.md", status="implemented",
              folded_into=["Foo"])
    assert errors(repo) == []


def test_broken_link_reports_file_line(repo: Path) -> None:
    write_pair(repo, "02_Specs/Foo", "# A\n\nsee [x](Missing.zh.md) and [y](Foo.en.md#a)\n")
    found = [f for f in lint(repo) if f.rule == "DOC_LINK"]
    assert len(found) == 2  # one per language file
    assert all("Missing.zh.md" in f.message for f in found)
    assert found[0].line == 10  # 7 frontmatter lines, then body line 3


def test_links_in_code_and_external_links_are_ignored(repo: Path) -> None:
    body = "# A\n\n[w](https://example.com) [m](mailto:a@b.c) [h](#top)\n\n```\n[x](nope.md)\n```\n"
    write_pair(repo, "02_Specs/Foo", body)
    assert errors(repo) == []


def test_worklog_retention_warns_but_never_fails(repo: Path) -> None:
    write_doc(repo, "00_Worklog/2026-01-01_Old.zh.md", status="record")
    found = lint(repo, today=dt.date(2026, 11, 26))
    assert [f.rule for f in found] == ["DOC_RETENTION"] and found[0].warning


def test_agent_entry_length_and_references(repo: Path) -> None:
    write_pair(repo, "01_Standards/0_00_Charter", doc_type="spec")
    (repo / "CLAUDE.md").write_text("see STD-0_00 and STD-0_09 and ADR-0001\n", encoding="utf-8")
    msgs = sorted(f.message for f in lint(repo) if f.rule == "DOC_AGENT_ENTRY")
    assert msgs == ["cites ADR-0001, which does not exist", "cites STD-0_09, which does not exist"]
    (repo / "CLAUDE.md").write_text("x\n" * 201, encoding="utf-8")
    assert [f.rule for f in lint(repo)] == ["DOC_AGENT_ENTRY"]


def test_placeholder_ids_in_agent_entry_are_not_references(repo: Path) -> None:
    (repo / "CLAUDE.md").write_text("<convention> (STD-x_xx) (ADR-xxxx)\n", encoding="utf-8")
    assert errors(repo) == []


# ── adoption options: unsuffixed primary files, ignore globs ─────────────


def set_config(repo: Path, **changes: object) -> None:
    import yaml

    path = repo / "governance.yaml"
    data = yaml.safe_load(path.read_text(encoding="utf-8"))
    for key, value in changes.items():
        if key == "unsuffixed_primary":
            data["languages"]["unsuffixed_primary"] = value
        else:
            data[key] = value
    path.write_text(yaml.safe_dump(data, allow_unicode=True), encoding="utf-8")


def test_unsuffixed_mode_pairs_plain_md_with_translation(repo: Path) -> None:
    set_config(repo, unsuffixed_primary=True)
    write_doc(repo, "02_Specs/Foo.md")
    write_doc(repo, "02_Specs/Foo.en.md")
    assert errors(repo) == []


def test_unsuffixed_mode_rejects_suffixed_primary(repo: Path) -> None:
    set_config(repo, unsuffixed_primary=True)
    write_doc(repo, "02_Specs/Foo.zh.md")
    write_doc(repo, "02_Specs/Foo.en.md")
    found = rules(repo)
    assert "DOC_STRAY_FILE" in found and "DOC_BILINGUAL_MISSING" in found


def test_unsuffixed_mode_still_requires_translation_in_bilingual_layers(repo: Path) -> None:
    set_config(repo, unsuffixed_primary=True)
    write_doc(repo, "02_Specs/Foo.md")
    found = [f for f in lint(repo) if f.rule == "DOC_BILINGUAL_MISSING"]
    assert found and "Foo.en.md" in found[0].message


def test_ignore_globs_exclude_paths(repo: Path) -> None:
    (repo / "docs" / "02_Specs").mkdir(parents=True)
    (repo / "docs" / "02_Specs" / "README.md").write_text("# hi\n", encoding="utf-8")
    assert rules(repo) == {"DOC_STRAY_FILE"}
    set_config(repo, ignore=["*/README.md"])
    assert errors(repo) == []


def test_missing_frontmatter_is_reported_once_and_other_checks_still_run(repo: Path) -> None:
    p = repo / "docs" / "02_Specs"
    p.mkdir(parents=True)
    (p / "bad name.zh.md").write_text("# x\n" + "y\n" * 900, encoding="utf-8")
    (p / "bad name.en.md").write_text("# x\n" + "y\n" * 900, encoding="utf-8")
    zh = sorted(f.rule for f in lint(repo) if f.path.endswith("bad name.zh.md"))
    assert zh == ["DOC_FRONTMATTER", "DOC_NAMING", "DOC_SIZE"]


def test_tools_find_the_root_by_walking_up(tmp_path: Path) -> None:
    from govlib import find_root

    (tmp_path / "governance.yaml").write_text("x: 1\n", encoding="utf-8")
    deep = tmp_path / "tools" / "docs_governance"
    deep.mkdir(parents=True)
    assert find_root(deep) == tmp_path


def test_links_outside_the_repository_are_broken_even_if_they_exist_locally(repo: Path) -> None:
    outside = repo.parent / "outside_note.md"
    outside.write_text("x\n", encoding="utf-8")
    write_pair(repo, "02_Specs/Foo", "# A\n\n[n](../../../outside_note.md)\n")
    found = [f for f in lint(repo) if f.rule == "DOC_LINK"]
    assert found and all("outside the repository" in f.message for f in found)
