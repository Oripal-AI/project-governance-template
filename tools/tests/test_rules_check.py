from __future__ import annotations

import datetime as dt
from pathlib import Path

import yaml

from conftest import write_pair
from govlib import load_config
from rules_check import check, ci_reachable, parse_makefile, render

TODAY = dt.date(2026, 11, 26)


def rule(**over: object) -> dict[str, object]:
    base: dict[str, object] = {
        "id": "X_RULE",
        "title": {"zh": "规则", "en": "Rule"},
        "source": "STD-0_00 §1",
        "enforcement": {"type": "lint", "target": "docs-lint"},
        "status": "enforced",
    }
    base.update(over)
    return base


def run(repo: Path, *rules: dict[str, object]) -> list[str]:
    write_pair(repo, "01_Standards/0_00_Charter", doc_type="spec")
    (repo / "rules.yaml").write_text(yaml.safe_dump({"rules": list(rules)}), encoding="utf-8")
    return check(load_config(repo), today=TODAY)


def test_registered_lint_rule_reachable_from_ci_is_clean(repo: Path) -> None:
    assert run(repo, rule()) == []


def test_ci_reachability_follows_prerequisites(repo: Path) -> None:
    targets = parse_makefile(repo / "Makefile")
    reachable = ci_reachable(repo, targets)
    assert {"check", "docs-check", "docs-lint", "test-tools", "lint-tools"} <= reachable
    assert "new-doc" not in reachable


def test_paper_rule_without_enforcement_fails(repo: Path) -> None:
    errs = run(repo, rule(enforcement={}))
    assert len(errs) == 1 and "paper rule" in errs[0]


def test_missing_make_target_fails(repo: Path) -> None:
    errs = run(repo, rule(enforcement={"type": "lint", "target": "lint-nope"}))
    assert any("does not exist" in e for e in errs)


def test_target_not_run_by_ci_fails(repo: Path) -> None:
    errs = run(repo, rule(enforcement={"type": "lint", "target": "new-doc"}))
    assert any("not run by any CI workflow" in e for e in errs)


def test_review_rule_needs_checklist_item(repo: Path) -> None:
    assert run(repo, rule(enforcement={"type": "review", "target": "R-GATES"})) == []
    errs = run(repo, rule(enforcement={"type": "review", "target": "R-NOPE"}))
    assert any("[R-NOPE]" in e for e in errs)


def test_baseline_rule_needs_ratchet_status_and_file(repo: Path) -> None:
    enf = {"type": "baseline", "target": "docs-lint", "baseline": "foo"}
    errs = run(repo, rule(enforcement=enf, status="enforced"))
    assert any("status `ratchet`" in e for e in errs)
    assert any("foo.json is missing" in e for e in errs)
    (repo / "lint-baselines").mkdir()
    (repo / "lint-baselines" / "foo.json").write_text("{}", encoding="utf-8")
    assert run(repo, rule(enforcement=enf, status="ratchet")) == []


def test_ratchet_status_requires_baseline_type(repo: Path) -> None:
    errs = run(repo, rule(status="ratchet"))
    assert any("requires enforcement.type `baseline`" in e for e in errs)


def test_planned_rule_needs_owner_and_future_due(repo: Path) -> None:
    planned = {"status": "planned", "enforcement": {"type": "lint", "target": "lint-later"}}
    assert any("owner" in e for e in run(repo, rule(**planned, due=dt.date(2027, 1, 1))))
    ok = run(repo, rule(**planned, owner="@a", due=dt.date(2027, 1, 1)))
    assert ok == []
    late = run(repo, rule(**planned, owner="@a", due=dt.date(2026, 1, 1)))
    assert any("past due" in e for e in late)


def test_source_must_cite_existing_document(repo: Path) -> None:
    errs = run(repo, rule(source="STD-9_99 §1"))
    assert any("source" in e for e in errs)


def test_duplicate_ids_and_missing_titles(repo: Path) -> None:
    errs = run(repo, rule(), rule(title={"zh": "只有中文"}))
    assert any("duplicate" in e for e in errs) and any("title.en" in e for e in errs)


def test_matrix_renders_both_languages(repo: Path) -> None:
    run(repo, rule(status="planned", owner="@a", due=dt.date(2027, 1, 1)))
    cfg = load_config(repo)
    zh, en = render(cfg, "zh"), render(cfg, "en")
    assert "| X_RULE | 规则 |" in zh and "计划中（截止 2027-01-01，负责人 @a）" in zh
    assert "| X_RULE | Rule |" in en and "planned (due 2027-01-01, owner @a)" in en
