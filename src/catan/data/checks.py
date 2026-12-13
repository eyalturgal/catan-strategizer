"""Checks that a batch's tables agree with the games they record.

Run at the end of every build (scripts/sim_batch.py, scripts/build_tables.py).
A failure stops the build and names the game. Each problem starts with
"<batch> game <seed>: " and the name of the check that found it:

- players:   4 players per game, in seats 1 to 4
- winner:    a finished game has exactly one winner, with 10+ points; an
             unfinished game has no winner. Another player may also have 10:
             Longest Road can switch on someone else's turn when a settlement
             cuts a road (game 1001220 in F_0_4000 ends 10 to 10)
- hand:      each player's card records add up to the hand they end with
- negative:  nobody ever holds fewer than 0 of a card
- bank:      the players never hold more than the bank's 19 of a resource
- pieces:    at most 5 settlements, 4 cities and 15 roads
- points:    buildings, Longest Road, Largest Army and victory point cards
             add up to the final points
- buildings: the buildings at the end match the build moves
- move:      each move changed the cards the way the rules say (a city costs
             3 ore and 2 wheat, a 7 gives nobody anything, a stolen card
             leaves one hand and arrives in another ...)
- board:     one board per board name, and each starting hand is what the
             board gives at the second settlement's corner. This catches
             corners or hexes numbered wrongly (say after a Catanatron
             upgrade), which would quietly corrupt every opening feature
- deals:     robber deals (Phase 4 part 2): a kept "no block" put the robber
             on none of the agreer's buildings and a kept "no steal" didn't
             rob them and stayed on the posted hex; every kept payment is a real trade of those two cards
             later that turn; a player with honesty 1.0 never broke a promise;
             every grudge follows a promise broken to that player, and a long
             grudge's two players never trade again; every agreed promise ends
             (and a kept spare is followed by its payment or favor)

The card records are read from the game's hands, so "hand" alone can't fail
on a correct recording; "move" is the check that the cards follow the rules.
"""

from collections import Counter, defaultdict

import pandas as pd

from catan.board.board import DESERT, RESOURCES, board_from_text
from catan.board.grid import HEX_CORNERS
from catan.board.production import spot

KEY = ["batch", "game_seed"]
PKEY = KEY + ["seat"]
BANK_CARDS = 19  # of each resource (docs/RULES.md)
PIECES = {"settlements": 5, "cities": 4, "roads": 15}

# Card changes that never depend on the dice or other hands: (card, change) for the mover
COSTS = {
    "build_city": [("ore", -3), ("wheat", -2)],
    "build_settlement": [("wood", -1), ("brick", -1), ("sheep", -1), ("wheat", -1)],  # in play
    "build_road": [("wood", -1), ("brick", -1)],  # unless free (setup, Road Building)
    "buy_development_card": [("sheep", -1), ("wheat", -1), ("ore", -1)],
    "play_knight_card": [("knight", -1)],
    "play_road_building": [("road_building", -1)],
    "play_year_of_plenty": [("year_of_plenty", -1)],
    "play_monopoly": [("monopoly", -1)],
}


def _label(df: pd.DataFrame) -> pd.Series:
    return df["batch"].astype(str) + " game " + df["game_seed"].astype(str) + ": "


def _problems(df: pd.DataFrame, message) -> list[str]:
    """One problem per row of df; message(row) says what's wrong."""
    return [label + message(row) for label, (_, row) in zip(_label(df), df.iterrows())]


def _final_turns(raw) -> pd.DataFrame:
    t = raw["turns"]
    return t[t["final"]]


# --- one function per check ---------------------------------------------------------

def _players(raw, s) -> list[str]:
    seats = s["players"].groupby(KEY)["seat"].apply(lambda x: sorted(int(v) for v in x)).reset_index()
    bad = seats[seats["seat"].apply(lambda x: x != [1, 2, 3, 4])]
    missing = raw["games"][KEY].merge(seats[KEY], how="left", indicator=True).query("_merge == 'left_only'")
    return (_problems(bad, lambda r: f"players: seats {r['seat']}, expected [1, 2, 3, 4]")
            + _problems(missing, lambda r: "players: no player rows"))


def _winner(raw, s) -> list[str]:
    p = s["players"].merge(raw["games"][KEY + ["finished"]], on=KEY)
    p["points"] = p["points"].astype("Int64")
    g = p.groupby(KEY)
    per = pd.DataFrame({
        "finished": g["finished"].first().astype(bool),
        "winners": g["won"].sum(),
        "winner_points": p[p["won"]].groupby(KEY)["points"].min(),
    }).reset_index()
    fin = per[per["finished"]]
    return (
        _problems(fin[fin["winners"] != 1], lambda r: f"winner: {r['winners']} winners in a finished game")
        + _problems(fin[(fin["winners"] == 1) & (fin["winner_points"] < 10)],
                    lambda r: f"winner: the winner has only {r['winner_points']} points")
        + _problems(per[~per["finished"] & (per["winners"] > 0)], lambda r: "winner: an unfinished game has a winner")
    )


def _hand(raw, s) -> list[str]:
    cards = raw["cards"]
    kind = cards["card"].isin(RESOURCES).map({True: "cards_in_hand", False: "dev_cards_in_hand"})
    totals = cards.assign(kind=kind).pivot_table(index=PKEY, columns="kind", values="change", aggfunc="sum")
    final = _final_turns(raw).set_index(PKEY)[["cards_in_hand", "dev_cards_in_hand"]]
    both = final.join(totals.reindex(columns=final.columns).add_suffix("_recorded")).fillna(0).reset_index()
    problems = []
    for col, what in (("cards_in_hand", "resource cards"), ("dev_cards_in_hand", "development cards")):
        bad = both[both[col] != both[f"{col}_recorded"]]
        problems += _problems(bad, lambda r, col=col, what=what: (
            f"hand: seat {r['seat']} ends with {r[col]} {what}, but the card records add up to {r[col + '_recorded']}"))
    return problems


def _negative(raw, s) -> list[str]:
    c = raw["cards"].sort_values(PKEY + ["card", "move"])
    c = c.assign(held=c.groupby(PKEY + ["card"])["change"].cumsum())
    bad = c[c["held"] < 0].drop_duplicates(PKEY + ["card"])
    return _problems(bad, lambda r: f"negative: seat {r['seat']} holds {r['held']} {r['card']} after move {r['move']}")


def _bank(raw, s) -> list[str]:
    c = raw["cards"][raw["cards"]["card"].isin(RESOURCES)]
    per_move = c.groupby(KEY + ["card", "move"])["change"].sum().reset_index()
    per_move["held"] = per_move.groupby(KEY + ["card"])["change"].cumsum()
    bad = per_move[per_move["held"] > BANK_CARDS].drop_duplicates(KEY + ["card"])
    return _problems(bad, lambda r: f"bank: the players hold {r['held']} {r['card']} after move {r['move']} "
                                    f"(the bank has {BANK_CARDS})")


def _pieces(raw, s) -> list[str]:
    final = _final_turns(raw)
    problems = []
    for piece, most in PIECES.items():
        problems += _problems(final[final[piece] > most],
                              lambda r, piece=piece, most=most: f"pieces: seat {r['seat']} has {r[piece]} {piece} "
                                                                f"(at most {most})")
    return problems


def _points(raw, s) -> list[str]:
    final = _final_turns(raw).merge(s["players"][PKEY + ["vp_cards"]], on=PKEY, how="left")
    counted = (final["settlements"] + 2 * final["cities"] + 2 * final["longest_road"].astype(int)
               + 2 * final["largest_army"].astype(int) + final["vp_cards"].fillna(0))
    bad = final.assign(counted=counted)[counted != final["points"]]
    return _problems(bad, lambda r: f"points: seat {r['seat']} has {r['points']} points, but its buildings and cards "
                                    f"make {r['counted']}")


def _buildings(raw, s) -> list[str]:
    m = raw["moves"]
    built = (m[m["type"].isin(["build_settlement", "build_city", "build_road"])]
             .pivot_table(index=PKEY, columns="type", values="move", aggfunc="count")
             .reindex(columns=["build_settlement", "build_city", "build_road"]).fillna(0))
    final = _final_turns(raw).set_index(PKEY)[["settlements", "cities", "roads"]].join(built).fillna(0).reset_index()
    expected = {
        "settlements": final["build_settlement"] - final["build_city"],
        "cities": final["build_city"],
        "roads": final["build_road"],
    }
    problems = []
    for col, exp in expected.items():
        bad = final.assign(expected=exp)[final[col] != exp]
        problems += _problems(bad, lambda r, col=col: f"buildings: seat {r['seat']} ends with {r[col]} {col}, "
                                                      f"but its build moves make {int(r['expected'])}")
    return problems


def _move(raw, s) -> list[str]:
    moves = raw["moves"]
    movers = moves[KEY + ["move", "type", "phase", "seat", "victim_seat", "card", "give", "give_count", "get",
                          "die_1", "die_2"]].rename(columns={"seat": "mover", "card": "move_card"})
    quiet = ["end_turn", "offer_trade", "accept_trade", "reject_trade", "cancel_trade"]
    cards = raw["cards"].merge(movers, on=KEY + ["move"], how="left")
    problems: list[pd.DataFrame] = []

    def flag(rows: pd.DataFrame, why: str):
        if len(rows):
            problems.append(rows[KEY + ["move", "type"]].drop_duplicates(KEY + ["move"]).assign(why=why))

    resource = cards["card"].isin(RESOURCES)
    seven = cards["die_1"] + cards["die_2"] == 7
    flag(cards[cards["type"].isna()], "a card change with no move")
    flag(cards[cards["type"].isin(quiet) | ((cards["type"] == "roll") & seven)],
         "cards changed on a move that gives nothing")
    flag(cards[(cards["type"] == "roll") & ~seven & ((cards["change"] <= 0) | ~resource)],
         "a roll took cards away or gave a non-resource")
    setup_settle = (cards["type"] == "build_settlement") & (cards["phase"] == "setup")
    flag(cards[setup_settle & ((cards["change"] <= 0) | ~resource | (cards["seat"] != cards["mover"]))],
         "a setup settlement did more than give its owner resources")

    # Moves whose card changes are fully known: build the expected changes and compare
    exact = moves[moves["type"].isin(COSTS) | moves["type"].isin(["maritime_trade", "discard_resource",
                                                                   "move_robber", "confirm_trade"])]
    exact = exact[~((exact["type"] == "build_settlement") & (exact["phase"] == "setup"))]
    has_cards = exact.merge(raw["cards"][KEY + ["move"]].drop_duplicates(), on=KEY + ["move"], how="left",
                            indicator=True)["_merge"].eq("both").to_numpy()
    exact = exact[~((exact["type"] == "build_road") & ~has_cards)]  # free roads change nothing
    expected = []

    def expect(rows, seat_col, card, change):
        if len(rows):
            expected.append(pd.DataFrame({
                **{k: rows[k].to_numpy() for k in KEY + ["move"]},
                "seat": rows[seat_col].to_numpy(),
                "card": rows[card].to_numpy() if card in rows.columns else card,
                "change": rows[change].to_numpy() if isinstance(change, str) else change,
            }))

    for kind, costs in COSTS.items():
        rows = exact[exact["type"] == kind]
        for card, change in costs:
            expect(rows, "seat", card, change)
    expect(exact[exact["type"] == "buy_development_card"], "seat", "card", 1)
    trades = exact[exact["type"] == "maritime_trade"]
    expect(trades.assign(n=-trades["give_count"]), "seat", "give", "n")
    expect(trades, "seat", "get", 1)
    expect(exact[exact["type"] == "discard_resource"], "seat", "card", -1)
    robbed = exact[(exact["type"] == "move_robber") & exact["card"].notna()]
    expect(robbed, "victim_seat", "card", -1)
    expect(robbed, "seat", "card", 1)
    plenty = exact[exact["type"] == "play_year_of_plenty"].assign(card=lambda d: d["card"].str.split(","))
    expect(plenty.explode("card"), "seat", "card", 1)
    # A player trade: the offerer gives trade_give and gets trade_get; the partner the other way round
    deals = exact[exact["type"] == "confirm_trade"]
    for column, offerer_sign in (("trade_give", -1), ("trade_get", 1)):
        each = deals.assign(card=deals[column].str.split(",")).explode("card")
        expect(each, "seat", "card", offerer_sign)
        expect(each, "partner_seat", "card", -offerer_sign)

    exp = pd.concat(expected, ignore_index=True) if expected else pd.DataFrame(columns=KEY + ["move", "seat", "card",
                                                                                            "change"])
    exp = exp.astype({"seat": "Int64", "card": "string", "change": "Int64"})
    exp = exp.groupby(KEY + ["move", "seat", "card"])["change"].sum().rename("expected").reset_index()
    act = cards.merge(exact[KEY + ["move"]], on=KEY + ["move"])
    act = act[~((act["type"] == "play_monopoly") & act["card"].isin(RESOURCES))]  # checked below
    act = act.groupby(KEY + ["move", "seat", "card"])["change"].sum().rename("actual").reset_index()
    both = exp.merge(act, on=KEY + ["move", "seat", "card"], how="outer").fillna({"expected": 0, "actual": 0})
    wrong = both[both["expected"] != both["actual"]].merge(movers[KEY + ["move", "type"]], on=KEY + ["move"])
    flag(wrong, "the card changes don't match the move")

    # Monopoly: the mover gains exactly what the others lose, of the named resource only
    mono = cards[(cards["type"] == "play_monopoly") & resource]
    flag(mono[mono["card"] != mono["move_card"]], "a Monopoly moved a resource it didn't name")
    net = mono.groupby(KEY + ["move", "type"])["change"].sum().reset_index()
    flag(net[net["change"] != 0], "a Monopoly's cards don't balance")

    if not problems:
        return []
    found = pd.concat(problems, ignore_index=True).drop_duplicates(KEY + ["move", "why"])
    return _problems(found, lambda r: f"move: move {r['move']} ({r['type']}): {r['why']}")


def _board(raw, s) -> list[str]:
    games = raw["games"]
    boards = games.drop_duplicates(["board_id", "terrains", "numbers", "harbors"])
    clash = boards[boards["board_id"].duplicated()].drop_duplicates("board_id")
    problems = _problems(clash, lambda r: f"board: the name {r['board_id']} is used for different boards")

    moves = raw["moves"]
    setup = moves[(moves["type"] == "build_settlement") & (moves["phase"] == "setup")].sort_values(KEY + ["move"])
    second = setup[setup.groupby(PKEY).cumcount() == 1][KEY + ["move", "seat", "corner"]]
    gains = raw["cards"].merge(second[KEY + ["move", "seat"]], on=KEY + ["move", "seat"])
    gains = gains[gains["change"] > 0]
    got = {
        key: sorted(c for c, n in zip(g["card"], g["change"]) for _ in range(int(n)))
        for key, g in gains.groupby(PKEY)
    }
    texts = games.set_index(KEY)[["terrains", "numbers", "harbors"]]
    built = {}
    bad = []
    for batch, seed, seat, corner in second[KEY + ["seat", "corner"]].itertuples(index=False):
        text = tuple(texts.loc[(batch, seed)])
        board = built.setdefault(text, board_from_text(*text))
        expected = sorted(t for t, _ in spot(board, int(corner)).tiles if t != DESERT)
        if got.get((batch, seed, seat), []) != expected:
            bad.append({"batch": batch, "game_seed": seed, "seat": seat, "corner": corner,
                        "expected": expected, "got": got.get((batch, seed, seat), [])})
    return problems + _problems(pd.DataFrame(bad, columns=["batch", "game_seed", "seat", "corner", "expected", "got"]),
                                lambda r: f"board: seat {r['seat']}'s second settlement (corner {r['corner']}) "
                                          f"should give {r['expected']} on this board, but gave {r['got']}")


def _plain(df: pd.DataFrame) -> pd.DataFrame:
    """The same rows with pandas' missing values as None, so plain comparisons work row by row."""
    return df.astype(object).where(df.notna(), None)


def _deals(raw, s) -> list[str]:
    deals = raw.get("deals")
    if deals is None or deals.empty:
        return []
    deals, moves = _plain(deals), raw["moves"]
    builds = defaultdict(list)  # (batch, seed, seat) -> [(move, corner)]
    for r in _plain(moves[moves["type"].isin(["build_settlement", "build_city"])]).itertuples(index=False):
        builds[(r.batch, r.game_seed, r.seat)].append((r.move, r.corner))
    victims = {(r.batch, r.game_seed, r.move): r.victim_seat
               for r in _plain(moves[moves["type"] == "move_robber"]).itertuples(index=False)}
    trades = defaultdict(list)  # (batch, seed) -> confirm_trade rows
    for r in _plain(moves[moves["type"] == "confirm_trade"]).itertuples(index=False):
        trades[(r.batch, r.game_seed)].append(r)
    games = raw["games"]
    honest = {(g["batch"], g["game_seed"], seat) for _, g in games.iterrows() for seat in range(1, 5)
              if "honesty=1.0" in str(g.get(f"bot_{seat}", ""))}

    posted_hex = {(r.batch, r.game_seed, r.move): r.hex for r in deals.itertuples(index=False)
                  if r.event == "post" and str(r.deal).startswith("no_steal")}
    bad = []
    broken = defaultdict(list)  # (batch, seed, cheater, cheated) -> moves
    counts = defaultdict(Counter)  # (batch, seed) -> (what, poster, agreer) -> n
    for r in deals.itertuples(index=False):
        game = (r.batch, r.game_seed)

        def flag(why):
            bad.append({"batch": r.batch, "game_seed": r.game_seed, "move": r.move, "why": why})

        if r.event == "answer" and r.result == "agreed":
            counts[game][("agreed", r.partner_seat, r.seat)] += 1
        elif r.event == "spare":
            counts[game][("spare", r.seat, r.partner_seat)] += 1
            if r.result == "kept":
                counts[game][("kept", r.seat, r.partner_seat)] += 1
        elif r.event in ("pay", "favor"):
            counts[game][("debt", r.partner_seat, r.seat)] += 1
        if r.result == "broken":
            broken[(*game, r.seat, r.partner_seat)].append(r.move)
            if (*game, r.seat) in honest:
                flag("a player with honesty 1.0 broke a promise")
        if r.event == "spare" and r.result == "kept":
            if r.deal.startswith("no_block"):
                corners = set(HEX_CORNERS[int(r.hex)])
                if any(m < r.move and c in corners for m, c in builds[(*game, r.partner_seat)]):
                    flag("a kept no block promise put the robber on the agreer's hex")
            else:
                if victims.get((*game, r.move)) == r.partner_seat:
                    flag("a kept no steal promise robbed the agreer")
                if posted_hex.get((*game, r.move)) != r.hex:
                    flag("a kept no steal promise left the posted hex")
        if r.event == "pay" and r.result == "kept" and not any(
                t.move > r.move and t.turn == r.turn and t.seat == r.partner_seat and t.partner_seat == r.seat
                and t.trade_give == r.card_given and t.trade_get == r.card for t in trades[game]):
            flag("a kept payment with no trade of those cards later that turn")
        if r.event == "grudge":
            if not any(m <= r.move for m in broken[(*game, r.partner_seat, r.seat)]):
                flag("a grudge with no promise broken to that player before it")
            if r.result == "long" and any(t.move > r.move and {t.seat, t.partner_seat} == {r.seat, r.partner_seat}
                                          for t in trades[game]):
                flag("a long grudge, yet the two players traded afterwards")
    for (batch, seed), c in counts.items():
        pairs = {(poster, agreer) for _, poster, agreer in c}
        for poster, agreer in sorted(pairs):
            if c[("agreed", poster, agreer)] != c[("spare", poster, agreer)] or \
                    c[("kept", poster, agreer)] != c[("debt", poster, agreer)]:
                bad.append({"batch": batch, "game_seed": seed, "move": None,
                            "why": f"an unfinished promise between seats {poster} and {agreer}"})
    found = pd.DataFrame(bad, columns=KEY + ["move", "why"])
    return _problems(found, lambda r: f"deals: move {r['move']}: {r['why']}")


CHECKS = (_players, _winner, _hand, _negative, _bank, _pieces, _points, _buildings, _move, _board, _deals)


def find_problems(raw: dict[str, pd.DataFrame], summaries: dict[str, pd.DataFrame]) -> list[str]:
    """Every problem found, each naming its batch, game and check. Empty means all good."""
    return [problem for check in CHECKS for problem in check(raw, summaries)]


def check_or_raise(raw: dict[str, pd.DataFrame], summaries: dict[str, pd.DataFrame]) -> None:
    """Raise ValueError listing the first 20 problems, if there are any."""
    problems = find_problems(raw, summaries)
    if problems:
        raise ValueError(f"{len(problems)} problems in the tables, for example:\n" + "\n".join(problems[:20]))
