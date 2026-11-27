from __future__ import annotations

import json
import subprocess
import sys
from pathlib import Path

SCRIPT = Path(__file__).resolve().parents[2] / "scripts" / "lint_baseline.py"


def run_script(tmp: Path, mode: str, lines: list[str], exit_code: int = 1,
               *extra: str) -> subprocess.CompletedProcess[str]:
    """Run lint_baseline.py against a fake lint that prints `lines` and exits `exit_code`."""
    fake = tmp / "fake_lint.py"
    fake.write_text(
        "import sys\n"
        f"print('\\n'.join({lines!r}))\n"
        f"sys.exit({exit_code})\n",
        encoding="utf-8",
    )
    # run a copy whose REPO_ROOT is tmp so baselines land in tmp/lint-baselines
    (tmp / "scripts").mkdir(exist_ok=True)
    copy = tmp / "scripts" / "lint_baseline.py"
    copy.write_text(SCRIPT.read_text(encoding="utf-8"), encoding="utf-8")
    return subprocess.run(
        [sys.executable, str(copy), mode, "demo", "--cwd", ".", *extra, "--",
         sys.executable, str(fake)],
        capture_output=True, text=True, check=False,
    )


V1 = "src/a.py:3:1 — RULE_A: bad"
V2 = "src/a.py:9:1 — RULE_A: bad again"
V3 = "src/b.py:1: RULE_B: other"


def test_update_writes_counts_per_file_and_rule(tmp_path: Path) -> None:
    proc = run_script(tmp_path, "update", [V1, V2, V3])
    assert proc.returncode == 0, proc.stdout
    data = json.loads((tmp_path / "lint-baselines" / "demo.json").read_text(encoding="utf-8"))
    assert data["total"] == 3
    assert data["counts"] == {"src/a.py": {"RULE_A": 2}, "src/b.py": {"RULE_B": 1}}


def test_check_passes_at_or_below_baseline_and_suggests_tightening(tmp_path: Path) -> None:
    run_script(tmp_path, "update", [V1, V2, V3])
    same = run_script(tmp_path, "check", [V2, V1, V3])  # moved lines, same counts
    assert same.returncode == 0
    fewer = run_script(tmp_path, "check", [V1])
    assert fewer.returncode == 0 and "lint-baselines-update" in fewer.stdout


def test_check_fails_on_new_violation(tmp_path: Path) -> None:
    run_script(tmp_path, "update", [V1])
    proc = run_script(tmp_path, "check", [V1, V2])
    assert proc.returncode == 1
    assert "src/a.py: RULE_A 1 → 2" in proc.stdout


def test_crashed_lint_is_not_clean(tmp_path: Path) -> None:
    run_script(tmp_path, "update", [V1])
    proc = run_script(tmp_path, "check", ["panic: cannot compile"], 2)
    assert proc.returncode == 1 and "without reporting violations" in proc.stdout


def test_clean_lint_exit_zero_passes(tmp_path: Path) -> None:
    run_script(tmp_path, "update", [V1])
    proc = run_script(tmp_path, "check", ["all good"], 0)
    assert proc.returncode == 0


def test_custom_pattern(tmp_path: Path) -> None:
    lines = ["[RULE_X] in lib/c.ts line 4"]
    pattern = r"^\[(?P<rule>[A-Z_]+)\] in (?P<path>\S+) line \d+"
    proc = run_script(tmp_path, "update", lines, 1, "--pattern", pattern)
    assert proc.returncode == 0
    data = json.loads((tmp_path / "lint-baselines" / "demo.json").read_text(encoding="utf-8"))
    assert data["counts"] == {"lib/c.ts": {"RULE_X": 1}}
