"""The two commands, run for real on 6 games in a temporary folder (about 15 seconds)."""

import os
import subprocess
import sys
from pathlib import Path

import pandas as pd

from catan.data import load

PROJECT = Path(__file__).resolve().parents[1]


def run(*args):
    return subprocess.run([sys.executable, *args], capture_output=True, text=True, cwd=PROJECT,
                          env={**os.environ, "PYTHONHASHSEED": "0"})


def test_sim_batch_then_build_tables(tmp_path):
    r = run("scripts/sim_batch.py", "t", "0", "6", "F", "F", "F", "F",
            "--workers", "2", "--part-size", "4", "--root", str(tmp_path))
    assert r.returncode == 0, r.stderr
    assert len(list((tmp_path / "raw" / "sim" / "t" / "moves").glob("part-*.parquet"))) == 2
    players = load("t", "players", root=tmp_path)
    assert len(players) == 24
    assert sorted(players["game_seed"].unique()) == [1_000_000 + n for n in range(6)]
    assert (load("t", "games", root=tmp_path)["board_id"] == [f"gen:{n}" for n in range(6)]).all()

    again = run("scripts/sim_batch.py", "t", "0", "6", "F", "F", "F", "F", "--root", str(tmp_path))
    assert again.returncode != 0 and "already exists" in again.stderr

    rebuilt = run("scripts/build_tables.py", "t", "--root", str(tmp_path))
    assert rebuilt.returncode == 0, rebuilt.stderr
    assert load("t", "players", root=tmp_path).equals(players)


def test_sim_batch_with_traders(tmp_path):
    from catan.sim.trader import Dials

    r = run("scripts/sim_batch.py", "tt", "0", "4", "F", "T", "T(max_offers=1)", "T",
            "--workers", "2", "--root", str(tmp_path))
    assert r.returncode == 0, r.stderr
    bots = set(load("tt", "players", root=tmp_path)["bot"])
    assert bots == {"F", Dials().name(), Dials(max_offers=1).name()}
    summary = run("scripts/gate2.py", "tt", "--root", str(tmp_path))
    assert summary.returncode == 0, summary.stderr
    assert "trades per game" in summary.stdout


def test_gate1_with_traders(tmp_path):
    import pandas as pd

    from catan.sim.trader import Dials

    out = tmp_path / "gate1_T.parquet"
    r = run("scripts/gate1.py", str(out), "0", "2", "T", "--workers", "2")
    assert r.returncode == 0, r.stderr
    rows = pd.read_parquet(out)
    assert len(rows) == 16  # 2 boards, each played strong and weak, 4 players
    assert set(rows.loc[rows["forced"], "bot"]) == {f"{Dials().name()} forced {m}" for m in ("strong", "weak")}
    assert set(rows.loc[~rows["forced"], "bot"]) == {Dials().name()}

    base = tmp_path / "gate1_F.parquet"
    assert run("scripts/gate1.py", str(base), "0", "2", "F", "--workers", "2").returncode == 0
    compared = run("scripts/trading_openings.py", str(base), str(out))
    assert compared.returncode == 0, compared.stderr
    assert "A2, change in the gap" in compared.stdout and "identical to the baseline" in compared.stdout


def test_paired_dials(tmp_path):
    import json

    r = run("scripts/paired_dials.py", "0", "4", "T(min_value=1)", "--workers", "2", "--root", str(tmp_path))
    assert r.returncode == 0, r.stderr
    saved = json.loads((tmp_path / "tuning" / "paired_0_4.json").read_text())
    assert set(saved["wins"]) == {"T", "T(min_value=1)"}
    assert all(len(w) == 4 and set(w) <= {0, 1} for w in saved["wins"].values())
    assert "T(min_value=1):" in r.stdout and "difference" in r.stdout


def test_trader_reference(tmp_path):
    for batch, bot in (("f", "F"), ("t", "T")):
        r = run("scripts/sim_batch.py", batch, "0", "3", bot, bot, bot, bot, "--workers", "2", "--root", str(tmp_path))
        assert r.returncode == 0, r.stderr
    r = run("scripts/trader_reference.py", "f", "t", "--root", str(tmp_path))
    assert r.returncode == 0, r.stderr
    assert r.stdout.count("rolls per game") == 2 and "paired by game" in r.stdout


def test_paired_dials_with_opponents(tmp_path):
    import json

    base, candidate, opponents = "T(deals=1)", "T(deals=1,agree_min=inf)", "T(deals=1,honesty=0.5)"
    r = run("scripts/paired_dials.py", "0", "2", candidate, "--base", base, "--opponents", opponents,
            "--workers", "2", "--root", str(tmp_path))
    assert r.returncode == 0, r.stderr
    assert base in r.stdout and candidate in r.stdout and opponents in r.stdout
    (saved_file,) = (tmp_path / "tuning").glob("paired_0_2*.json")
    saved = json.loads(saved_file.read_text())
    assert saved["opponents"] == opponents and set(saved["wins"]) == {base, candidate}


def test_paired_files_for_different_opponents_dont_overwrite(tmp_path):
    for opponents in ("T(deals=1,honesty=1)", "T(deals=1,honesty=0.5)"):
        r = run("scripts/paired_dials.py", "0", "1", "T(deals=1,agree_min=inf)", "--base", "T(deals=1)",
                "--opponents", opponents, "--workers", "1", "--root", str(tmp_path))
        assert r.returncode == 0, r.stderr
    assert len(list((tmp_path / "tuning").glob("paired_0_1*.json"))) == 2


def test_deals_report(tmp_path):
    dealer = "T(deals=1)"
    r = run("scripts/sim_batch.py", "d", "0", "3", dealer, dealer, dealer, dealer, "--workers", "2",
            "--root", str(tmp_path))
    assert r.returncode == 0, r.stderr
    r = run("scripts/deals_report.py", "d", "--root", str(tmp_path))
    assert r.returncode == 0, r.stderr
    for words in ("posts per robber move", "kept", "broken", "rolls per game", "seats 1 to 4 won"):
        assert words in r.stdout


def test_paired_dials_picks_up_where_it_left_off(tmp_path):
    import json

    first = run("scripts/paired_dials.py", "0", "2", "T(min_value=1)", "--workers", "2", "--root", str(tmp_path))
    assert first.returncode == 0, first.stderr
    again = run("scripts/paired_dials.py", "0", "2", "T(min_value=1)", "T(max_offers=1)", "--workers", "2",
                "--root", str(tmp_path))
    assert again.returncode == 0, again.stderr
    assert "T: already played" in again.stdout and "T(min_value=1): already played" in again.stdout
    assert "T(max_offers=1): already played" not in again.stdout
    saved = json.loads((tmp_path / "tuning" / "paired_0_2.json").read_text())
    assert set(saved["wins"]) == {"T", "T(min_value=1)", "T(max_offers=1)"}
    assert saved["wins"]["T(min_value=1)"] == json.loads(json.dumps(saved["wins"]["T(min_value=1)"]))


def test_t2_openings_runs_resumes_and_reports(tmp_path):
    import pandas as pd

    out = tmp_path / "t2"
    args = ("scripts/t2_openings.py", str(out), "0", "3", "--chunk", "2", "--workers", "2")
    r = run(*args)
    assert r.returncode == 0, r.stderr
    assert sorted(p.name for p in out.glob("*.parquet")) == ["chunk_0_1.parquet", "chunk_2_2.parquet"]
    rows = pd.concat(pd.read_parquet(p) for p in out.glob("*.parquet"))
    assert len(rows) == 48  # 3 boards x 4 versions x 4 players
    assert set(rows["condition"]) == {"none", "trading"} and set(rows["version"]) == {"fill", "focused"}
    red = rows[rows["forced"]]
    same = red.groupby(["board_id", "version"])[["start_corner_1", "start_corner_2"]].nunique()
    assert (same == 1).all().all()  # the same setup with and without trading

    (out / "chunk_2_2.parquet").unlink()
    again = run(*args)
    assert again.returncode == 0, again.stderr
    assert "skipping chunk_0_1" in again.stdout
    assert (out / "chunk_2_2.parquet").exists()

    summary = run("scripts/t2_openings.py", str(out), "--summary")
    assert summary.returncode == 0, summary.stderr
    for text in ("boards:", "CHECK same setup corners in both conditions: OK", "H1", "H2", "H3", "bot games"):
        assert text in summary.stdout, text


def test_trainer_compare_script(tmp_path):
    r = run("scripts/sim_batch.py", "c", "0", "4", "F", "F", "F", "F", "--workers", "2", "--root", str(tmp_path))
    assert r.returncode == 0, r.stderr
    report = run("scripts/trainer_compare.py", "c", "--root", str(tmp_path))
    assert report.returncode == 0, report.stderr
    for text in ("4 games, 16 players, 4 boards", "first corner: 16 of 16", "start_pips: 16 of 16",
                 "1. BOARDS", "scarcest resource", "2. DRAFTING", "gap to the best spot", "3. OPENING MISTAKES",
                 "under 10 pips", "no wheat", "none of the scarcest", "bot games"):
        assert text in report.stdout, text


def test_build_reference_script(tmp_path):
    for batch in ("ra", "rb"):
        r = run("scripts/sim_batch.py", batch, "0" if batch == "ra" else "4", "4", "T", "T", "T", "T",
                "--workers", "2", "--root", str(tmp_path))
        assert r.returncode == 0, r.stderr
    report = run("scripts/build_reference.py", "ra", "rb", "--root", str(tmp_path))
    assert report.returncode == 0, report.stderr
    for text in ("reference players: 32", "cutoff", "held-out check", "within-game check", "bot games",
                 "cities first", "roads and settlements", "development cards"):
        assert text in report.stdout, text
    assert (tmp_path / "processed" / "reference" / "reference.json").exists()
    assert (tmp_path / "processed" / "reference" / "players.parquet").exists()


def test_archetypes_script(tmp_path):
    r = run("scripts/sim_batch.py", "a", "0", "12", "T", "T", "T", "T", "--workers", "2", "--root", str(tmp_path))
    assert r.returncode == 0, r.stderr
    report = run("scripts/archetypes.py", "a", "--root", str(tmp_path), "--real", str(tmp_path / "missing.csv"))
    assert report.returncode == 0, report.stderr
    for text in ("players:", "never reached 4 visible points:", "stability", "group 0", "win rate", "by seat",
                 "by opening pips", "real games: skipped", "bot games"):
        assert text in report.stdout, text

    real = tmp_path / "real.csv"
    real.write_text(
        "gameNum,player,points,me,2,3,4,5,6,7,8,9,10,11,12,settlement1,,,,,,settlement2,,,,,,production,"
        "tradeGain,robberCardsGain,totalGain,tradeLoss,robberCardsLoss,tribute,totalLoss,totalAvailable\n"
        "1,1,10,1,1,2,3,4,5,6,5,4,3,2,1,6,O,8,W,0,3G,5,L,9,C,0,B,40,5,2,47,6,1,0,7,40\n"
        "1,2,7,,1,2,3,4,5,6,5,4,3,2,1,11,S,4,S,0,2L,10,O,12,W,3,S,30,5,2,37,6,1,0,7,30\n")
    checked = run("scripts/archetypes.py", "a", "--root", str(tmp_path), "--real", str(real))
    assert checked.returncode == 0, checked.stderr
    for text in ("real games: 2 players", "puts a bot in its own group", "without the recorder",
                 "by luck alone", "opened on a harbor: real 100.0%"):
        assert text in checked.stdout, text

    missing = run("scripts/archetypes.py", "a", "NOPE", "--root", str(tmp_path), "--real", str(tmp_path / "x.csv"))
    assert missing.returncode == 0, missing.stderr
    assert "batch not found: NOPE" in missing.stdout and "even vs odd" in missing.stdout


def test_s9_script_runs_and_resumes(tmp_path):
    out = tmp_path / "s9"
    args = ("scripts/s9_harbors.py", str(out), "9000", "2", "--chunk", "1", "--workers", "2")
    r = run(*args)
    assert r.returncode == 0, r.stderr
    (out / "chunk_9001_9001.parquet").unlink()
    again = run(*args)
    assert again.returncode == 0, again.stderr
    assert "skipping chunk_9000_9000" in again.stdout
    assert (out / "chunk_9001_9001.parquet").exists()
    saved = pd.read_parquet(out / "chunk_9000_9000.parquet")
    assert {"actions", "ports_end"} <= set(saved.columns)
    summary = run("scripts/s9_harbors.py", str(out), "--summary")
    assert summary.returncode == 0, summary.stderr
    for text in ("CHECK", "harbor type", "identical across", "H1", "H2", "own pick not on a harbor", "H3", "H4",
                 "without trading", "bot games"):
        assert text in summary.stdout, text


def test_corner_mismatches_counts_boards_where_the_draft_moved():
    import sys

    import pandas as pd

    sys.path.insert(0, str(PROJECT / "scripts"))
    from s9_harbors import corner_mismatches

    rows = [{"board_n": b, "condition": "trading", "version": v, "start_corner_1": 31,
             "start_corner_2": 10 if (b, v) == (2, "off") else 33 if v != "own" else 14}
            for b in (1, 2) for v in ("own", "match", "3:1", "off")]
    assert corner_mismatches(pd.DataFrame(rows)) == 1
    rows[4]["start_corner_1"] = 30  # board 2, "own": a different first corner is a mismatch too
    assert corner_mismatches(pd.DataFrame(rows)) == 1
    rows[0]["start_corner_1"] = 30  # board 1, "own"
    assert corner_mismatches(pd.DataFrame(rows)) == 2


def _gate1_file(path, strong_pips: int, weak_pips: int, boards: int = 4):
    rows = []
    for b in range(boards):
        for version, p in (("strong", strong_pips), ("weak", weak_pips)):
            rows.append({"board_id": f"gen:{b}", "version": version, "forced": True, "start_harbors": "",
                         "pips_wood": p, "pips_brick": p, "pips_sheep": p, "pips_wheat": p, "pips_ore": p})
            rows.append({"board_id": f"gen:{b}", "version": version, "forced": False, "start_harbors": "",
                         "pips_wood": 1, "pips_brick": 1, "pips_sheep": 1, "pips_wheat": 1, "pips_ore": 1})
    pd.DataFrame(rows).to_parquet(path)
    return str(path)


def test_gate1_check_passes_when_strong_scores_above_weak(tmp_path, capsys, monkeypatch):
    import sys

    from conftest import make_reference

    monkeypatch.syspath_prepend(str(PROJECT / "scripts"))
    sys.modules.pop("build_reference", None)
    import build_reference

    ref = make_reference()  # wins likelier with more pips
    assert build_reference.gate1_check(ref, _gate1_file(tmp_path / "g.parquet", 7, 2)) is True
    out = capsys.readouterr().out
    assert "Gate 1 check" in out and "100.0% of 4 boards" in out and "PASS" in out
    monkeypatch.setattr(build_reference, "GATE1_SHARE", 1.01)  # an impossible bar must fail
    assert build_reference.gate1_check(ref, _gate1_file(tmp_path / "g.parquet", 7, 2)) is False
    assert "FAIL" in capsys.readouterr().out
