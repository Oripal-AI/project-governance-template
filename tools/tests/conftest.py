"""Fixtures: an isolated copy of the governance skeleton in a temp directory.

Tests build their own documents inside it, so they exercise detection logic on
constructed input and never assert the state of the real repository (STD-0_02 R5).
"""

from __future__ import annotations

import datetime as dt
import shutil
from pathlib import Path
from typing import Any

import pytest
import yaml

from govlib import Config, load_config

REPO = Path(__file__).resolve().parents[2]
SKELETON = ["governance.yaml", "templates", "Makefile", ".github"]


@pytest.fixture
def repo(tmp_path: Path) -> Path:
    for name in SKELETON:
        src = REPO / name
        if src.is_dir():
            shutil.copytree(src, tmp_path / name)
        else:
            shutil.copy2(src, tmp_path / name)
    (tmp_path / "docs").mkdir()
    (tmp_path / "rules.yaml").write_text("rules: []\n", encoding="utf-8")
    return tmp_path


@pytest.fixture
def cfg(repo: Path) -> Config:
    return load_config(repo)


def write_doc(root: Path, relpath: str, body: str = "# Title\n\nText.\n", **fm: Any) -> Path:
    """Write docs/<relpath> with frontmatter defaults that pass the charter."""
    front: dict[str, Any] = {
        "title": "T",
        "status": "active",
        "version": "1.0",
        "updated": dt.date(2026, 11, 26),
        "owner": "@o",
    }
    front.update(fm)
    front = {k: v for k, v in front.items() if v is not None}
    path = root / "docs" / relpath
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text("---\n" + yaml.safe_dump(front, allow_unicode=True, sort_keys=False)
                    + "---\n" + body, encoding="utf-8")
    return path


def write_pair(root: Path, relstem: str, body: str = "# Title\n\nText.\n", **fm: Any) -> None:
    write_doc(root, f"{relstem}.zh.md", body, **fm)
    write_doc(root, f"{relstem}.en.md", body, **fm)
