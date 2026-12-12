"""Where a batch of games lives on disk, and how to save and load its tables.

A batch is one run of scripts/sim_batch.py: the same bots, a range of game
numbers, and a name such as "F_0_4000".

    data/raw/sim/<batch>/<table>/part-00000.parquet   the record of every game
    data/processed/<batch>/<table>.parquet             summaries built from it

Raw tables: games, moves, cards, turns (src/catan/sim/recorder.py). They are
saved in parts, a few hundred games each, so a big batch never has to fit in
memory at once. Summary tables: players, boards, games
(src/catan/data/summaries.py). Nothing under data/ is ever committed.
"""

import re
import shutil
from pathlib import Path

import pandas as pd

DATA_ROOT = Path(__file__).resolve().parents[3] / "data"
RAW_TABLES = ("games", "moves", "cards", "turns", "deals")
SUMMARY_TABLES = ("players", "boards", "games")

_NAME = re.compile(r"[A-Za-z0-9_-]+")
_ID = {"batch": "string", "game_seed": "Int64", "source": "string"}

# The type of every raw column. "Int64" is a whole number that can be missing,
# so every part file has the same columns and types, even when a column
# happens to be empty in one part (no 2:1 trades in those games, say).
DTYPES: dict[str, dict[str, str]] = {
    "games": {
        **_ID, "board_id": "string", "terrains": "string", "numbers": "string", "harbors": "string",
        **{f"bot_{s}": "string" for s in range(1, 5)}, **{f"color_{s}": "string" for s in range(1, 5)},
        "winner_seat": "Int64", "finished": "boolean", "turns": "Int64", "rolls": "Int64",
        "catanatron_version": "string", "code_version": "string",
        "vps_to_win": "Int64", "discard_limit": "Int64", "friendly_robber": "boolean",
    },
    "moves": {
        **_ID, "move": "Int64", "turn": "Int64", "phase": "string", "seat": "Int64", "type": "string",
        "corner": "Int64", "road": "Int64", "hex": "Int64", "victim_seat": "Int64", "card": "string",
        "die_1": "Int64", "die_2": "Int64", "give": "string", "give_count": "Int64", "get": "string",
        "trade_give": "string", "trade_get": "string", "partner_seat": "Int64",
    },
    "cards": {**_ID, "move": "Int64", "seat": "Int64", "card": "string", "change": "Int64"},
    "deals": {
        **_ID, "move": "Int64", "turn": "Int64", "event": "string", "deal": "string", "seat": "Int64",
        "partner_seat": "Int64", "card": "string", "card_given": "string", "hex": "Int64", "result": "string",
    },
    "turns": {
        **_ID, "turn": "Int64", "final": "boolean", "seat": "Int64", "points": "Int64",
        "visible_points": "Int64", "settlements": "Int64", "cities": "Int64", "roads": "Int64",
        "road_length": "Int64", "longest_road": "boolean", "largest_army": "boolean",
        "knights_played": "Int64", "cards_in_hand": "Int64", "dev_cards_in_hand": "Int64",
    },
}


def _check_name(batch: str) -> None:
    if not isinstance(batch, str) or not _NAME.fullmatch(batch):
        raise ValueError(f"batch name {batch!r}: use only letters, digits, _ and -")


def raw_dir(batch: str, root: Path | None = None) -> Path:
    _check_name(batch)
    return Path(root or DATA_ROOT) / "raw" / "sim" / batch


def processed_dir(batch: str, root: Path | None = None) -> Path:
    _check_name(batch)
    return Path(root or DATA_ROOT) / "processed" / batch


def start_batch(batch: str, overwrite: bool = False, root: Path | None = None) -> None:
    """Make an empty folder for a new batch. An existing batch is kept unless overwrite."""
    raw, processed = raw_dir(batch, root), processed_dir(batch, root)
    if raw.exists() or processed.exists():
        if not overwrite:
            raise FileExistsError(f"batch {batch} already exists; add --overwrite to replace it")
        for folder in (raw, processed):
            shutil.rmtree(folder, ignore_errors=True)
    raw.mkdir(parents=True)


def to_frames(records: list[dict[str, list[dict]]]) -> dict[str, pd.DataFrame]:
    """Many games' tables (as the recorder returns them) joined into one table each."""
    frames = {}
    for table in RAW_TABLES:
        rows = [row for record in records for row in record.get(table, [])]
        df = pd.DataFrame(rows, columns=None if rows else list(DTYPES[table]))
        frames[table] = df.astype({c: t for c, t in DTYPES[table].items() if c in df.columns})
    return frames


def save_part(batch: str, part: int, frames: dict[str, pd.DataFrame], root: Path | None = None) -> None:
    """Save one part of a batch: one file per raw table."""
    for table, df in frames.items():
        folder = raw_dir(batch, root) / table
        folder.mkdir(parents=True, exist_ok=True)
        df.to_parquet(folder / f"part-{part:05d}.parquet", index=False)


def save_summaries(batch: str, summaries: dict[str, pd.DataFrame], root: Path | None = None) -> None:
    folder = processed_dir(batch, root)
    folder.mkdir(parents=True, exist_ok=True)
    for table, df in summaries.items():
        df.to_parquet(folder / f"{table}.parquet", index=False)


def _not_found(batch: str, table: str, root: Path | None) -> FileNotFoundError:
    return FileNotFoundError(
        f"batch {batch} has no {table} table under {Path(root or DATA_ROOT)}. "
        "Play the batch with scripts/sim_batch.py, or rebuild its summaries with scripts/build_tables.py"
    )


def _read_parts(batch: str, table: str, root: Path | None) -> pd.DataFrame:
    parts = sorted((raw_dir(batch, root) / table).glob("part-*.parquet"))
    if not parts and table == "deals" and (raw_dir(batch, root) / "moves").is_dir():
        # A batch saved before robber deals existed (Phase 4 part 2): no deals were made
        return pd.DataFrame({c: pd.Series(dtype=t) for c, t in DTYPES[table].items()})
    if not parts:
        raise _not_found(batch, table, root)
    df = pd.concat([pd.read_parquet(p) for p in parts], ignore_index=True)
    # Batches saved before a column existed (e.g. the trade columns, Phase 4) get it as empty
    missing = {c: t for c, t in DTYPES[table].items() if c not in df.columns}
    return df.assign(**{c: pd.Series(pd.NA, index=df.index, dtype=t) for c, t in missing.items()})


def _load_one(batch: str, table: str, root: Path | None) -> pd.DataFrame:
    if table not in RAW_TABLES + SUMMARY_TABLES:
        raise ValueError(f"no table named {table!r}; tables: {', '.join(dict.fromkeys(RAW_TABLES + SUMMARY_TABLES))}")
    summary = processed_dir(batch, root) / f"{table}.parquet"
    if table in SUMMARY_TABLES and summary.exists():
        return pd.read_parquet(summary)
    if table in RAW_TABLES:
        return _read_parts(batch, table, root)
    raise _not_found(batch, table, root)


def load_raw(batch: str, root: Path | None = None) -> dict[str, pd.DataFrame]:
    """All the raw tables of a batch (never the summaries)."""
    return {table: _read_parts(batch, table, root) for table in RAW_TABLES}


def load(batches: str | list[str], table: str, root: Path | None = None) -> pd.DataFrame:
    """One table of one or more batches (stacked in the order given).

    A summary table if it has been built, otherwise the raw table of that name.
    "boards" has one row per board even when batches share boards (gen:0 is the
    same board in every batch), so joining players to boards never counts a
    player twice. Two different boards under one name are refused.
    """
    names = [batches] if isinstance(batches, str) else list(batches)
    df = pd.concat([_load_one(b, table, root) for b in names], ignore_index=True)
    if table == "boards":
        df = df.drop_duplicates(ignore_index=True)
        clashes = df["board_id"][df["board_id"].duplicated()].unique().tolist()
        if clashes:
            raise ValueError(f"different boards share these names: {clashes}")
    return df
