"""Build a batch's summary tables from its raw tables, check them, and save them."""

from pathlib import Path

import pandas as pd

from catan.data.checks import check_or_raise
from catan.data.store import load_raw, save_summaries
from catan.data.summaries import build_summaries


def build_batch(batch: str, root: Path | None = None) -> dict[str, pd.DataFrame]:
    """Load the raw tables, build the summaries, run every check, save. Returns the summaries.

    Stops with a ValueError (and saves nothing) if any check finds a problem.
    """
    raw = load_raw(batch, root)
    summaries = build_summaries(raw)
    check_or_raise(raw, summaries)
    save_summaries(batch, summaries, root)
    return summaries
