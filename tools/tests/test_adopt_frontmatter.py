from __future__ import annotations

import datetime as dt
import subprocess
from pathlib import Path

import pytest
import yaml

from adopt_frontmatter import derive, load_moves, map_status, render
from docs_lint import Linter
from govlib import load_config


def unsuffixed(repo: Path) -> None:
    path = repo / "governance.yaml"
    data = yaml.safe_load(path.read_text(encoding="utf-8"))
    data["languages"]["unsuffixed_primary"] = True
    for layer in data["layers"].values():
        layer["bilingual"] = "optional"
    path.write_text(yaml.safe_dump(data, allow_unicode=True), encoding="utf-8")


def commit(repo: Path, files: dict[str, str]) -> None:
    for rel, text in files.items():
        p = repo / rel
        p.parent.mkdir(parents=True, exist_ok=True)
        p.write_text(text, encoding="utf-8")
    env = {"GIT_COMMITTER_DATE": "2026-05-04T10:00:00", "GIT_AUTHOR_DATE": "2026-05-04T10:00:00",
           "GIT_AUTHOR_NAME": "t", "GIT_AUTHOR_EMAIL": "t@t", "GIT_COMMITTER_NAME": "t",
           "GIT_COMMITTER_EMAIL": "t@t", "PATH": "/usr/bin:/bin"}
    subprocess.run(["git", "init", "-q"], cwd=repo, check=True)
    subprocess.run(["git", "add", "-A"], cwd=repo, check=True)
    subprocess.run(["git", "commit", "-qm", "x"], cwd=repo, check=True, env=env)


@pytest.mark.parametrize(("raw", "kind", "expected"), [
    ("**APPROVED** — signed off", "standard", "active"),
    ("✅ FROZEN (2026-04-22)", "standard", "active"),
    ("✅ FROZEN (2026-04-22)", "design", "frozen"),
    ("v0.1 DRAFT · 方向已由 owner 确认", "design", "draft"),
    ("AUTHORITATIVE（模型定稿）", "standard", "active"),
    ("APPROVED, later SUPERSEDED by X", "standard", "superseded"),
    ("✅ 定稿(2026-07-04)", "standard", "active"),
    ("ACTIVE —— 设计已锁定,实现大部已落地", "standard", "active"),
    ("REVIEW — 待专家审核", "standard", "review"),
    ("🟢 已决策", "adr", "active"),
    ("Accepted（owner 判决）", "adr", "active"),
    ("v1.0 APPROVED", "design", "frozen"),
    ("❌ DEPRECATED — 由 X 取代", "standard", "deprecated"),
    ("whatever", "standard", None),
])
def test_status_keywords(raw: str, kind: str, expected: str | None) -> None:
    assert map_status(raw, kind) == expected


def test_derive_and_render_produce_lint_clean_frontmatter(repo: Path) -> None:
    unsuffixed(repo)
    commit(repo, {
        "docs/01_Standards/1_02_Foo_TSR.md":
            "# Foo TSR\n\n**Version**: 1.3\n**Status**: AUTHORITATIVE — sole SoT\n\nBody.\n",
    })
    cfg = load_config(repo)
    path = repo / "docs/01_Standards/1_02_Foo_TSR.md"
    out = derive(cfg, path, "@lead", "1.0")
    assert out.problem is None and out.frontmatter == {
        "title": "Foo TSR", "status": "active", "version": "1.3",
        "updated": dt.date(2026, 5, 4), "owner": "@lead", "doc_type": "tsr",
    }
    original = path.read_text(encoding="utf-8")
    path.write_text(render(out.frontmatter) + original, encoding="utf-8")
    assert path.read_text(encoding="utf-8").endswith(original)  # header kept verbatim
    assert [f for f in Linter(cfg, today=dt.date(2026, 11, 26)).run() if not f.warning] == []


def test_blockquote_header_and_default_version(repo: Path) -> None:
    unsuffixed(repo)
    commit(repo, {"docs/02_Specs/Bar.md": "# Bar\n\n> **状态**：APPROVED\n"})
    out = derive(load_config(repo), repo / "docs/02_Specs/Bar.md", "@o", "1.0")
    assert out.frontmatter and out.frontmatter["status"] == "active"
    assert out.frontmatter["version"] == "1.0"


def test_undecidable_documents_are_left_for_a_human(repo: Path) -> None:
    unsuffixed(repo)
    commit(repo, {
        "docs/02_Specs/NoStatus.md": "# x\n\nNo header at all.\n",
        "docs/05_Design/2026-01-01_Done.md": "# y\n\n**Status**: IMPLEMENTED\n",
        "docs/01_Standards/1_03_Old.md": "# z\n\n**Status**: SUPERSEDED\n",
    })
    cfg = load_config(repo)
    problems = {p.name: derive(cfg, p, "@o", "1.0").problem
                for p in (repo / "docs").rglob("*.md")}
    assert "no Status" in (problems["NoStatus.md"] or "")
    assert "'implemented'" in (problems["2026-01-01_Done.md"] or "")
    assert "'superseded'" in (problems["1_03_Old.md"] or "")


def test_override_sets_status_for_headerless_doc(repo: Path) -> None:
    unsuffixed(repo)
    commit(repo, {"docs/02_Specs/NoStatus.md": "# x\n\n> **AUTHORITATIVE** sole SoT\n"})
    cfg = load_config(repo)
    out = derive(cfg, repo / "docs/02_Specs/NoStatus.md", "@o", "1.0", override="active")
    assert out.problem is None and out.frontmatter and out.frontmatter["status"] == "active"
    bad = derive(cfg, repo / "docs/02_Specs/NoStatus.md", "@o", "1.0", override="frozen")
    assert bad.problem and "not allowed" in bad.problem


def test_moved_file_is_dated_from_its_old_path(repo: Path) -> None:
    unsuffixed(repo)
    commit(repo, {"docs/02_Specs/Old.md": "# x\n\n**Status**: APPROVED\n"})
    subprocess.run(["git", "mv", "docs/02_Specs/Old.md", "docs/02_Specs/New.md"], cwd=repo,
                   check=True)
    cfg = load_config(repo)
    new = repo / "docs/02_Specs/New.md"
    assert derive(cfg, new, "@o", "1.0").problem == "file has no git history (cannot date it)"
    log = repo / "moves.tsv"
    log.write_text("# header\n2026-11-26\tdocs/02_Specs/Old.md\tdocs/02_Specs/New.md\tx\n",
                   encoding="utf-8")
    out = derive(cfg, new, "@o", "1.0", moves=load_moves(repo, log))
    assert out.frontmatter and out.frontmatter["updated"] == dt.date(2026, 5, 4)
