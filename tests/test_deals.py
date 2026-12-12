"""Robber deals (Phase 4 part 2): settings, valuing robber moves, the table chat.

Design: docs/superpowers/specs/2026-12-12-robber-deals-design.md.
"""

import os
import subprocess
import sys

import pytest

from catan.sim.trader import Dials, parse_bot

# Two games played before deals existed (2026-12-12). With deals off they must
# replay move for move. The hash needs PYTHONHASHSEED=0, so it runs apart.
FINGERPRINT = """
import hashlib, json
from catan.board.examples import EXAMPLE_BOARD
from catan.sim.recorder import record_game
from catan.sim.trader import parse_bot
def fp(bots, seed):
    rec = record_game(EXAMPLE_BOARD, [parse_bot(b) for b in bots], seed, "example", "t")
    moves = rec.tables["moves"]
    h = hashlib.sha256(json.dumps(moves, sort_keys=True, default=str).encode()).hexdigest()[:16]
    g = rec.tables["games"][0]
    print((len(moves), g["winner_seat"], g["rolls"], sum(m["type"] == "confirm_trade" for m in moves), h))
fp(["T"] * 4, 7)
fp(["F", "T", "T", "T"], 3)
"""


def test_games_with_deals_off_replay_exactly():
    out = subprocess.run([sys.executable, "-c", FINGERPRINT], capture_output=True, text=True,
                         env={**os.environ, "PYTHONHASHSEED": "0"}, check=True).stdout.split("\n")
    assert out[0] == "(355, 1, 57, 21, '2b83af716b4a2016')"
    assert out[1] == "(365, 4, 76, 9, 'b31d6ddd71fcaef5')"


OLD = "T(caution=1.0,push=0.5,desperation=0.5,min_value=2.0,max_offers=2,team_up=0.5,table=open)"


def test_default_name_unchanged():
    assert Dials().name() == OLD and parse_bot("T").name == OLD
    assert parse_bot("T(deals=0,honesty=0.5)").name == OLD  # deal settings hidden while deals are off


def test_deal_settings_parse_and_name():
    bot = parse_bot("T(deals=1,honesty=0.7,post_min=-inf,agree_min=inf)")
    assert bot.name == OLD[:-1] + ",deals=1,honesty=0.7,grudge=1,long_grudge=0.1,post_min=-inf,agree_min=inf)"
    assert parse_bot(bot.name).name == bot.name


def test_bad_deal_settings():
    for spec in ("T(deals=2)", "T(grudge=0.5)"):
        with pytest.raises(ValueError, match="must be 0 or 1"):
            parse_bot(spec)
    for spec in ("T(honesty=1.5)", "T(long_grudge=-0.1)"):
        with pytest.raises(ValueError, match="must be between 0 and 1"):
            parse_bot(spec)
