"""Summary tables, built only from a batch's raw tables (the move records).

- players: one row per player per game: who they were, their opening, what
  they built and when, and where their cards came from
- boards: one row per board: pips per resource, the scarcest resource
- games: one row per game: the raw game row plus the number of 7s and the
  winner's bot

"Never happened" is empty, not 0: a player who never built a city has an
empty turn_first_city. Turn numbers follow the recorder (src/catan/sim/recorder.py):
0 in setup, then 1, 2, 3 ... one per player turn.
"""

import pandas as pd

from catan.board.board import RESOURCES, board_from_text
from catan.board.production import resource_pips, spot

KEY = ["batch", "game_seed"]
PKEY = KEY + ["seat"]

# The columns the Phase 2 runner's player rows have (src/catan/sim/runner.py),
# kept with the same names and meanings so older scripts keep working.
OLD_PLAYER_COLUMNS = [
    "game_seed", "board_id", "seat", "color", "bot", "won", "points", "rolls", "sevens",
    "start_corner_1", "start_corner_2", "start_pips", *[f"pips_{r}" for r in RESOURCES], "start_harbors",
]
COUNTED_MOVES = {  # column: move type, counted per player
    "dev_bought": "buy_development_card",
    "monopoly_played": "play_monopoly",
    "year_of_plenty_played": "play_year_of_plenty",
    "road_building_played": "play_road_building",
}


def build_summaries(raw: dict[str, pd.DataFrame]) -> dict[str, pd.DataFrame]:
    games = build_games(raw)
    return {"players": build_players(raw, games), "boards": build_boards(raw["games"]), "games": games}


# --- games ------------------------------------------------------------------------

def build_games(raw: dict[str, pd.DataFrame]) -> pd.DataFrame:
    moves = raw["moves"]
    rolls = moves[moves["type"] == "roll"]
    sevens = rolls[rolls["die_1"] + rolls["die_2"] == 7].groupby(KEY).size().rename("sevens").reset_index()
    games = raw["games"].merge(sevens, on=KEY, how="left")
    games["sevens"] = games["sevens"].fillna(0).astype("Int64")
    games["winner_bot"] = pd.array(
        [pd.NA if pd.isna(w) else row[f"bot_{w}"] for w, (_, row) in zip(games["winner_seat"], games.iterrows())],
        dtype="string",
    )
    return games


# --- boards -----------------------------------------------------------------------

def build_boards(games: pd.DataFrame) -> pd.DataFrame:
    rows = []
    for _, g in games.drop_duplicates("board_id").iterrows():
        board = board_from_text(g["terrains"], g["numbers"], g["harbors"])
        pips = resource_pips(board)
        fewest = min(pips.values())
        rows.append({
            "board_id": g["board_id"], "terrains": g["terrains"], "numbers": g["numbers"], "harbors": g["harbors"],
            **{f"pips_{r}": pips[r] for r in RESOURCES},
            "scarcest": ",".join(r for r in RESOURCES if pips[r] == fewest),
            "desert": board.desert,
        })
    return pd.DataFrame(rows).astype({"board_id": "string", "scarcest": "string"})


# --- players ----------------------------------------------------------------------

def _per_seat(base: pd.DataFrame, values: pd.DataFrame | pd.Series, fill=None) -> pd.DataFrame:
    """Join per-player values (indexed by batch, game_seed, seat) onto the player rows."""
    values = values.to_frame() if isinstance(values, pd.Series) else values
    out = base.merge(values.reset_index(), on=PKEY, how="left")
    if fill is not None:
        cols = list(values.columns)
        out[cols] = out[cols].fillna(fill).astype("Int64")
    return out


def _players_base(games: pd.DataFrame) -> pd.DataFrame:
    """Four rows per game: seat, color, bot, won, and the game's rolls and 7s."""
    parts = []
    for seat in range(1, 5):
        part = games[KEY + ["source", "board_id", "winner_seat", "rolls", "sevens"]].copy()
        part["seat"] = seat
        part["color"] = games[f"color_{seat}"]
        part["bot"] = games[f"bot_{seat}"]
        parts.append(part)
    base = pd.concat(parts, ignore_index=True)
    base["seat"] = base["seat"].astype("Int64")
    base["won"] = (base["seat"] == base["winner_seat"].astype("Int64")).fillna(False).astype(bool)
    return base.drop(columns="winner_seat").sort_values(PKEY, ignore_index=True)


def _openings(raw: dict[str, pd.DataFrame], base: pd.DataFrame) -> pd.DataFrame:
    """Starting corners, pips, harbors, numbers and resources, and the starting hand."""
    moves = raw["moves"]
    setup = moves[(moves["type"] == "build_settlement") & (moves["phase"] == "setup")].sort_values(KEY + ["move"])
    setup = setup.assign(nth=setup.groupby(PKEY).cumcount() + 1)
    corners = setup.pivot_table(index=PKEY, columns="nth", values="corner", aggfunc="first")
    corners.columns = [f"start_corner_{n}" for n in corners.columns]
    out = _per_seat(base, corners.astype("Int64"))

    boards = {
        bid: board_from_text(g["terrains"], g["numbers"], g["harbors"])
        for bid, g in raw["games"].drop_duplicates("board_id").set_index("board_id").iterrows()
    }
    features = []
    for board_id, c1, c2 in zip(out["board_id"], out["start_corner_1"], out["start_corner_2"]):
        first, second = spot(boards[board_id], int(c1)), spot(boards[board_id], int(c2))
        both = (first, second)
        features.append({
            "start_pips": first.pips + second.pips,
            **{f"pips_{r}": sum(sp.pips_by_resource.get(r, 0) for sp in both) for r in RESOURCES},
            "start_harbors": ",".join(h for h in (first.harbor, second.harbor) if h),
            "start_numbers": len({n for sp in both for _, n in sp.tiles if n is not None}),
            "start_resources": len({r for sp in both for r in sp.pips_by_resource}),
        })
    out = pd.concat([out, pd.DataFrame(features, index=out.index)], axis=1)

    # Starting hand: the cards gained on the second setup settlement
    second = setup[setup["nth"] == 2][KEY + ["move", "seat"]]
    gained = raw["cards"].merge(second, on=KEY + ["move", "seat"])
    gained = gained[gained["card"].isin(RESOURCES) & (gained["change"] > 0)]
    order = {r: i for i, r in enumerate(RESOURCES)}
    hands = gained.groupby(PKEY).apply(
        lambda g: ",".join(card for card, n in sorted(zip(g["card"], g["change"]), key=lambda x: order[x[0]])
                           for _ in range(n)),
        include_groups=False,
    ).rename("start_hand")
    out = _per_seat(out, hands)
    out["start_hand"] = out["start_hand"].fillna("").astype("string")
    return out


def _end_of_game(raw: dict[str, pd.DataFrame]) -> pd.DataFrame:
    turns = raw["turns"]
    cols = ["points", "settlements", "cities", "roads", "road_length", "longest_road", "largest_army",
            "knights_played"]
    return turns[turns["final"]].set_index(PKEY)[cols]


def _timing(raw: dict[str, pd.DataFrame]) -> pd.DataFrame:
    moves = raw["moves"].sort_values(KEY + ["move"])
    settlements = moves[moves["type"] == "build_settlement"]
    third = settlements[settlements.groupby(PKEY).cumcount() == 2].set_index(PKEY)["turn"]
    first = {
        "turn_first_city": moves[moves["type"] == "build_city"].groupby(PKEY)["turn"].min(),
        "turn_first_dev": moves[moves["type"] == "buy_development_card"].groupby(PKEY)["turn"].min(),
    }
    turns = raw["turns"]
    reached = {f"turn_{n}_points": turns[turns["points"] >= n].groupby(PKEY)["turn"].min() for n in (5, 7, 10)}
    return pd.DataFrame({"turn_third_settlement": third, **first, **reached}).astype("Int64")


def _card_sources(raw: dict[str, pd.DataFrame]) -> pd.DataFrame:
    """Where each player's cards came from and went, totalled over the game."""
    movers = raw["moves"][KEY + ["move", "type", "seat"]].rename(columns={"seat": "mover"})
    cards = raw["cards"].merge(movers, on=KEY + ["move"])
    res = cards[cards["card"].isin(RESOURCES)]
    mine = res["seat"] == res["mover"]
    gain, loss = res["change"] > 0, res["change"] < 0

    def by_resource(rows, prefix, sign=1):
        table = (rows.assign(n=rows["change"] * sign).pivot_table(index=PKEY, columns="card", values="n",
                                                                  aggfunc="sum"))
        return table.reindex(columns=list(RESOURCES)).add_prefix(prefix)

    def total(rows, name, sign=1):
        return (rows["change"] * sign).groupby([rows[k] for k in PKEY]).sum().rename(name)

    robber = res["type"] == "move_robber"
    return pd.concat([
        by_resource(res[(res["type"] == "roll") & gain], "dice_"),
        by_resource(res[(res["type"] == "maritime_trade") & gain], "bank_got_"),
        by_resource(res[(res["type"] == "maritime_trade") & loss], "bank_gave_", sign=-1),
        by_resource(res[(res["type"] == "confirm_trade") & gain], "player_got_"),
        by_resource(res[(res["type"] == "confirm_trade") & loss], "player_gave_", sign=-1),
        total(res[robber & mine & gain], "stolen"),
        total(res[robber & ~mine & loss], "robbed", sign=-1),
        total(res[(res["type"] == "discard_resource") & loss], "discarded", sign=-1),
        total(res[(res["type"] == "play_monopoly") & mine & gain], "monopoly_got"),
    ], axis=1)


def _counts(raw: dict[str, pd.DataFrame]) -> pd.DataFrame:
    moves, cards = raw["moves"], raw["cards"]
    trades = moves[moves["type"] == "maritime_trade"]
    deals = moves[moves["type"] == "confirm_trade"]
    # One DataFrame from all the counts at once, so a player who appears in only
    # some of them still keeps every count (missing ones become 0 when joined)
    return pd.DataFrame({
        **{col: moves[moves["type"] == kind].groupby(PKEY).size() for col, kind in COUNTED_MOVES.items()},
        **{f"trades_{n}to1": trades[trades["give_count"] == n].groupby(PKEY).size() for n in (4, 3, 2)},
        "trades_offered": moves[moves["type"] == "offer_trade"].groupby(PKEY).size(),
        "trades_made": pd.concat([
            deals[KEY + ["seat"]],
            deals[KEY + ["partner_seat"]].rename(columns={"partner_seat": "seat"}),
        ]).groupby(PKEY).size(),
        "vp_cards": cards[cards["card"] == "victory_point"].groupby(PKEY)["change"].sum(),
    })


def _deal_counts(raw: dict[str, pd.DataFrame]) -> pd.DataFrame:
    """Robber deals per player (Phase 4 part 2). A payment is also a player trade, in trades_made."""
    deals = raw.get("deals")
    if deals is None:
        deals = pd.DataFrame(columns=KEY + ["seat", "partner_seat", "event", "result"])
    promised = deals[deals["event"].isin(["spare", "pay", "favor"])]  # seat: whose promise it was
    paid = deals[(deals["event"] == "pay") & (deals["result"] == "kept")]  # seat: the agreer who paid
    by_poster = paid[KEY + ["partner_seat"]].rename(columns={"partner_seat": "seat"})
    return pd.DataFrame({
        "deals_posted": deals[deals["event"] == "post"].groupby(PKEY).size(),
        "deals_agreed": deals[(deals["event"] == "answer") & (deals["result"] == "agreed")].groupby(PKEY).size(),
        "promises_kept": promised[promised["result"] == "kept"].groupby(PKEY).size(),
        "promises_broken": promised[promised["result"] == "broken"].groupby(PKEY).size(),
        "deal_cards_got": by_poster.groupby(PKEY).size(),
        "deal_cards_paid": paid.groupby(PKEY).size(),
        "deal_trades": pd.concat([paid[PKEY], by_poster]).groupby(PKEY).size(),
    })


def build_players(raw: dict[str, pd.DataFrame], games: pd.DataFrame) -> pd.DataFrame:
    players = _players_base(games)
    players = _openings(raw, players)
    players = _per_seat(players, _end_of_game(raw))
    players = _per_seat(players, _counts(raw), fill=0)
    players = _per_seat(players, _deal_counts(raw), fill=0)
    players = _per_seat(players, _timing(raw))
    players = _per_seat(players, _card_sources(raw), fill=0)
    first = ["batch", "source"] + OLD_PLAYER_COLUMNS
    return players[first + [c for c in players.columns if c not in first]]
