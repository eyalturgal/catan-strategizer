"""Tuning the Trader's dials: the keep-or-not rule, and one tiny end-to-end run."""

import importlib.util
import json
import os
import subprocess
import sys
from pathlib import Path

PROJECT = Path(__file__).resolve().parents[1]


def tune_module():
    spec = importlib.util.spec_from_file_location("tune_trader", PROJECT / "scripts" / "tune_trader.py")
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


def test_keep_change():
    keep_change = tune_module().keep_change
    assert keep_change([1] * 60 + [0] * 40)        # clearly better
    assert not keep_change([1, -1] * 50)           # no difference
    assert not keep_change([-1] * 30 + [0] * 70)   # worse


def test_the_grid_covers_every_tuned_dial():
    module = tune_module()
    assert list(module.GRID) == ["caution", "push", "desperation", "min_value", "max_offers", "team_up"]
    assert module.GRID["caution"] == [0, 0.5, 1, 2]


def test_tuning_runs_end_to_end(tmp_path):
    r = subprocess.run([sys.executable, "scripts/tune_trader.py", "--games", "4", "--rounds", "1",
                        "--only", "caution", "--held-out", "4", "--workers", "4", "--root", str(tmp_path)],
                       capture_output=True, text=True, cwd=PROJECT, env={**os.environ, "PYTHONHASHSEED": "0"})
    assert r.returncode == 0, r.stderr
    (saved,) = (tmp_path / "tuning").glob("*.json")
    result = json.loads(saved.read_text())
    assert result["start"] == result["candidates"][0]["best_before"]
    assert len(result["candidates"]) == 3  # caution 0, 0.5 and 2 (1 is the start)
    assert "held_out" in result and "final" in result
