from __future__ import annotations

import subprocess
from pathlib import Path

import pytest

from move_doc import plan_and_apply


def git(repo: Path, *args: str) -> None:
    subprocess.run(["git", *args], cwd=repo, check=True, capture_output=True)


@pytest.fixture
def tree(repo: Path) -> Path:
    files = {
        "docs/01_Standards/0_06_Foo.md": "# Foo\n\nSee [bar](../02_Specs/Bar.md) and [self](#top).\n",
        "docs/01_Standards/0_06_Foo_V2.md": "# Foo v2 (different file)\n",
        "docs/02_Specs/Bar.md": "# Bar\n\nUses [foo](../01_Standards/0_06_Foo.md#rules).\n"
                                "Also `01_Standards/0_06_Foo.md` and docs/01_Standards/0_06_Foo_V2.md.\n",
        "docs/05_Design/2026-01-01_X.md": "[f](../01_Standards/0_06_Foo.md) 0_06_Foo.md\n",
        "services/a/main.go": "// See docs/01_Standards/0_06_Foo.md §3 (not mydocs/01_Standards/0_06_Foo.md)\n",
        "CLAUDE.md": "- rules: `docs/01_Standards/0_06_Foo.md`\n",
    }
    for rel, text in files.items():
        p = repo / rel
        p.parent.mkdir(parents=True, exist_ok=True)
        p.write_text(text, encoding="utf-8")
    git(repo, "init", "-q")
    git(repo, "add", "-A")
    return repo


def read(repo: Path, rel: str) -> str:
    return (repo / rel).read_text(encoding="utf-8")


def test_rename_rewrites_links_paths_and_bare_names(tree: Path) -> None:
    plan_and_apply(tree, tree / "docs/01_Standards/0_06_Foo.md",
                   tree / "docs/01_Standards/0_26_Foo.md", [])
    assert not (tree / "docs/01_Standards/0_06_Foo.md").exists()
    bar = read(tree, "docs/02_Specs/Bar.md")
    assert "](../01_Standards/0_26_Foo.md#rules)" in bar
    assert "`01_Standards/0_26_Foo.md`" in bar
    assert "docs/01_Standards/0_06_Foo_V2.md" in bar  # the similarly named file is untouched
    assert read(tree, "docs/05_Design/2026-01-01_X.md") == "[f](../01_Standards/0_26_Foo.md) 0_26_Foo.md\n"
    go = read(tree, "services/a/main.go")
    assert "See docs/01_Standards/0_26_Foo.md §3" in go
    assert "mydocs/01_Standards/0_06_Foo.md" in go  # not a path boundary
    assert "`docs/01_Standards/0_26_Foo.md`" in read(tree, "CLAUDE.md")


def test_move_to_other_directory_fixes_outgoing_links(tree: Path) -> None:
    plan_and_apply(tree, tree / "docs/01_Standards/0_06_Foo.md",
                   tree / "docs/90_Archive/0_06_Foo.md", [])
    moved = read(tree, "docs/90_Archive/0_06_Foo.md")
    assert "[bar](../02_Specs/Bar.md)" in moved and "[self](#top)" in moved
    assert "](../90_Archive/0_06_Foo.md#rules)" in read(tree, "docs/02_Specs/Bar.md")
    # bare filename unchanged when only the directory changes
    assert read(tree, "docs/05_Design/2026-01-01_X.md").endswith(" 0_06_Foo.md\n")


def test_moved_file_outgoing_links_recomputed_for_deeper_target(tree: Path) -> None:
    plan_and_apply(tree, tree / "docs/01_Standards/0_06_Foo.md",
                   tree / "docs/90_Archive/Standards/0_06_Foo.md", [])
    moved = read(tree, "docs/90_Archive/Standards/0_06_Foo.md")
    assert "[bar](../../02_Specs/Bar.md)" in moved


def test_also_dir_rewrites_paths_outside_repo(tree: Path, tmp_path_factory: pytest.TempPathFactory) -> None:
    mem = tmp_path_factory.mktemp("memory")
    (mem / "note.md").write_text("pointer: docs/01_Standards/0_06_Foo.md\n", encoding="utf-8")
    plan = plan_and_apply(tree, tree / "docs/01_Standards/0_06_Foo.md",
                          tree / "docs/01_Standards/0_26_Foo.md", [mem])
    assert (mem / "note.md").read_text(encoding="utf-8") == "pointer: docs/01_Standards/0_26_Foo.md\n"
    assert plan.changes[mem / "note.md"] == 1


def test_dry_run_changes_nothing(tree: Path) -> None:
    before = read(tree, "docs/02_Specs/Bar.md")
    plan = plan_and_apply(tree, tree / "docs/01_Standards/0_06_Foo.md",
                          tree / "docs/01_Standards/0_26_Foo.md", [], dry_run=True)
    assert plan.changes and (tree / "docs/01_Standards/0_06_Foo.md").exists()
    assert read(tree, "docs/02_Specs/Bar.md") == before


def test_refuses_missing_source_or_existing_target(tree: Path) -> None:
    with pytest.raises(SystemExit):
        plan_and_apply(tree, tree / "docs/nope.md", tree / "docs/x.md", [])
    with pytest.raises(SystemExit):
        plan_and_apply(tree, tree / "docs/01_Standards/0_06_Foo.md",
                       tree / "docs/01_Standards/0_06_Foo_V2.md", [])


def test_log_records_the_move(tree: Path) -> None:
    import subprocess as sp
    import sys

    script = Path(__file__).resolve().parents[1] / "move_doc.py"
    (tree / "tools").mkdir(exist_ok=True)
    for name in ("move_doc.py", "govlib.py"):
        (tree / "tools" / name).write_text((script.parent / name).read_text(encoding="utf-8"),
                                           encoding="utf-8")
    sp.run([sys.executable, str(tree / "tools/move_doc.py"), "docs/01_Standards/0_06_Foo.md",
            "docs/01_Standards/0_26_Foo.md", "--log", "moves.tsv", "--reason", "collision"],
           cwd=tree, check=True, capture_output=True)
    line = (tree / "moves.tsv").read_text(encoding="utf-8").strip()
    assert line.endswith("\tdocs/01_Standards/0_06_Foo.md\tdocs/01_Standards/0_26_Foo.md\tcollision")
