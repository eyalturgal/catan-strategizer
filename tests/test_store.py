"""Saving a batch's tables in parts, and loading them back by batch name.

Hand-written rows for tiny games, in a temporary folder: no simulation needed.
"""

import pytest

from catan.data import load
from catan.data.store import load_raw, raw_dir, save_part, save_summaries, start_batch, to_frames


def move(seed, n, **extra):
    row = {"batch": "a", "game_seed": seed, "source": "sim", "move": n, "turn": 0, "phase": "setup",
           "seat": 1, "type": "roll", "corner": None, "road": None, "hex": None, "victim_seat": None,
           "card": None, "die_1": 3, "die_2": 4, "give": None, "give_count": None, "get": None}
    return {**row, **extra}


def game(seed, batch="a", moves=None):
    """One tiny game's tables, as the recorder returns them."""
    return {
        "games": [{"batch": batch, "game_seed": seed, "source": "sim", "board_id": f"gen:{seed}",
                   "winner_seat": None, "finished": False, "turns": 1, "rolls": 1}],
        "moves": [{**m, "batch": batch} for m in (moves or [move(seed, 0), move(seed, 1)])],
        "cards": [{"batch": batch, "game_seed": seed, "source": "sim", "move": 1, "seat": 1,
                   "card": "ore", "change": 1}],
        "turns": [{"batch": batch, "game_seed": seed, "source": "sim", "turn": 1, "final": True,
                   "seat": 1, "points": 2}],
    }


def test_parts_load_back_as_one_table_in_order(tmp_path):
    start_batch("a", root=tmp_path)
    save_part("a", 0, to_frames([game(1)]), root=tmp_path)
    save_part("a", 1, to_frames([game(2)]), root=tmp_path)
    moves = load("a", "moves", root=tmp_path)
    assert moves["game_seed"].tolist() == [1, 1, 2, 2]
    assert moves["move"].tolist() == [0, 1, 0, 1]
    assert set(load_raw("a", root=tmp_path)) == {"games", "moves", "cards", "turns", "deals"}


def test_summary_tables_win_over_raw_tables_of_the_same_name(tmp_path):
    start_batch("a", root=tmp_path)
    frames = to_frames([game(1)])
    save_part("a", 0, frames, root=tmp_path)
    save_summaries("a", {"games": frames["games"].assign(sevens=0)}, root=tmp_path)
    assert "sevens" in load("a", "games", root=tmp_path).columns


def test_several_batches_load_together(tmp_path):
    for batch in ("a", "b"):
        start_batch(batch, root=tmp_path)
        save_part(batch, 0, to_frames([game(1, batch)]), root=tmp_path)
    assert load(["a", "b"], "moves", root=tmp_path)["batch"].unique().tolist() == ["a", "b"]


def test_a_missing_batch_says_how_to_make_it(tmp_path):
    with pytest.raises(FileNotFoundError, match="sim_batch.py"):
        load("nope", "players", root=tmp_path)


def test_an_unknown_table_is_refused(tmp_path):
    start_batch("a", root=tmp_path)
    save_part("a", 0, to_frames([game(1)]), root=tmp_path)
    with pytest.raises(ValueError, match="no table"):
        load("a", "nonsense", root=tmp_path)


def test_an_existing_batch_is_refused_without_overwrite(tmp_path):
    start_batch("a", root=tmp_path)
    with pytest.raises(FileExistsError, match="--overwrite"):
        start_batch("a", root=tmp_path)


def test_overwrite_removes_the_old_parts(tmp_path):
    start_batch("a", root=tmp_path)
    save_part("a", 0, to_frames([game(1)]), root=tmp_path)
    start_batch("a", overwrite=True, root=tmp_path)
    assert not list(raw_dir("a", root=tmp_path).rglob("*.parquet"))


def test_bad_batch_names_are_refused(tmp_path):
    for name in ["../x", "a b", ""]:
        with pytest.raises(ValueError):
            start_batch(name, root=tmp_path)


def test_parts_with_an_all_empty_column_still_load_together(tmp_path):
    start_batch("a", root=tmp_path)
    save_part("a", 0, to_frames([game(1)]), root=tmp_path)  # every move: give is empty
    trade = move(2, 1, type="maritime_trade", die_1=None, die_2=None, give="wood", give_count=4, get="ore")
    save_part("a", 1, to_frames([game(2, moves=[move(2, 0), trade])]), root=tmp_path)
    moves = load("a", "moves", root=tmp_path)
    assert moves["give"].dtype == "string"
    assert moves["give"].isna().sum() == 3 and moves["give_count"].dropna().tolist() == [4]


def test_boards_shared_by_batches_load_once(tmp_path):
    # Two batches played on the same generated boards: one row per board, so a join
    # of players to boards can't count anyone twice
    import pandas as pd

    board = pd.DataFrame({"board_id": ["gen:0", "gen:1"], "terrains": ["x", "y"], "pips_ore": [9, 8]})
    for batch in ("a", "b"):
        save_summaries(batch, {"boards": board}, root=tmp_path)
    assert load(["a", "b"], "boards", root=tmp_path)["board_id"].tolist() == ["gen:0", "gen:1"]


def test_two_different_boards_with_one_name_are_refused(tmp_path):
    import pandas as pd

    save_summaries("a", {"boards": pd.DataFrame({"board_id": ["mine"], "terrains": ["x"]})}, root=tmp_path)
    save_summaries("b", {"boards": pd.DataFrame({"board_id": ["mine"], "terrains": ["y"]})}, root=tmp_path)
    with pytest.raises(ValueError, match="mine"):
        load(["a", "b"], "boards", root=tmp_path)


def test_a_batch_recorded_before_player_trades_still_builds(raw, tmp_path):
    """Batches saved before Phase 4 have no trade columns in their moves; rebuilding them must still work."""
    from catan.data.build import build_batch

    old = {table: df.copy() for table, df in raw.items()}
    old["moves"] = old["moves"].drop(columns=["trade_give", "trade_get", "partner_seat"])
    start_batch("old", root=tmp_path)
    save_part("old", 0, old, root=tmp_path)
    summaries = build_batch("old", root=tmp_path)
    assert (summaries["players"]["trades_made"].fillna(0) == 0).all()
    moves = load_raw("old", root=tmp_path)["moves"]
    assert moves["partner_seat"].isna().all() and str(moves["partner_seat"].dtype) == "Int64"
