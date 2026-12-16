"""Strategizer page (Phase 5, v1): click in a board, pick a seat, mark the draft, get 3 routes in seconds.

Design: docs/superpowers/specs/2026-12-16-strategizer-v1-design.md. The routes
come from look-alike openings in 8,000 recorded bot games (data/processed/
reference/, built by scripts/build_reference.py); nothing is simulated here
except the setup draft, to predict what the other seats take.
"""

import random

import streamlit as st
from board_svg import board_html

from catan.board.board import board_from_text, board_to_text
from catan.board.dice import pips
from catan.board.examples import COLONIST_BOARDS, EXAMPLE_BOARD
from catan.board.generate import generate_board
from catan.board.production import all_spots, resource_pips, spot
from catan.strategizer.draft import check_placed
from catan.strategizer.entry import (HARBOR_PLACES, HARBOR_TYPES, HEX_ROWS, NUMBERS, TERRAINS, board_from_inputs,
                                     inputs_from_board, spiral_suggestion)
from catan.strategizer.reference import load_reference, reference_dir, seat_rates
from catan.strategizer.routes import routes_for

st.set_page_config(page_title="Strategizer", page_icon="🧭", layout="wide")

ICON = {"wood": "🌲", "brick": "🧱", "sheep": "🐑", "wheat": "🌾", "ore": "⛰️", "desert": "🏜️"}
QUICK = ["Random board"] + [f"Colonist screenshot {i}" for i in range(1, len(COLONIST_BOARDS) + 1)] + ["Example board"]
ss = st.session_state
for h in range(19):
    ss.setdefault(f"t{h}", None)
    ss.setdefault(f"n{h}", None)
for s in range(9):
    ss.setdefault(f"h{s}", None)


def pct(x: float) -> str:
    return f"{100 * x:.1f}%"


def load_board():
    choice = ss["quick"]
    if choice == "Random board":
        board = generate_board(seed=random.randrange(1_000_000))
    elif choice == "Example board":
        board = EXAMPLE_BOARD
    else:
        board = COLONIST_BOARDS[f"board{choice.rsplit(' ', 1)[1]}"]
    terrains, numbers, harbors = inputs_from_board(board)
    for h in range(19):
        ss[f"t{h}"], ss[f"n{h}"] = terrains[h], numbers[h]
    for s in range(9):
        ss[f"h{s}"] = harbors[s]
    ss["placed"] = []  # marks belong to the board they were made on


def clear_board():
    for h in range(19):
        ss[f"t{h}"], ss[f"n{h}"] = None, None
    for s in range(9):
        ss[f"h{s}"] = None
    ss["placed"] = []


def spiral_layout():
    """On Colonist's normal map: every hex's number, once 2 or more entered numbers fit exactly one spiral layout."""
    return spiral_suggestion([ss[f"t{h}"] for h in range(19)], [ss[f"n{h}"] for h in range(19)])


def fill_from_spiral():
    numbers = spiral_layout()
    if numbers:
        for h in range(19):
            ss[f"n{h}"] = numbers[h]


def desert_has_no_number(h: int):
    if ss[f"t{h}"] == "desert":
        ss[f"n{h}"] = None


def hex_tile(col, h: int):
    t, n = ss[f"t{h}"], ss[f"n{h}"]
    label = "?" if t is None else f"{ICON[t]} {'' if t == 'desert' else (n if n else '?')}"
    with col.popover(label, width="stretch", key=f"pop_t{h}"):
        st.segmented_control("Terrain", TERRAINS, key=f"t{h}", format_func=lambda x: f"{ICON[x]} {x}",
                             on_change=desert_has_no_number, args=(h,))
        if ss[f"t{h}"] != "desert":
            st.segmented_control("Number", NUMBERS, key=f"n{h}", format_func=lambda x: f"{x} {'•' * pips(x)}")


def harbor_tile(col, s: int):
    kind = ss[f"h{s}"]
    label = "?" if kind is None else "3:1" if kind == "3:1" else f"2:1 {ICON[kind]}"
    with col.popover(f"⚓ {label}", width="stretch", key=f"pop_h{s}"):
        st.segmented_control("Harbor type", HARBOR_TYPES, key=f"h{s}",
                             format_func=lambda x: "3:1 any" if x == "3:1" else f"2:1 {ICON[x]} {x}")


def board_rows():
    """Tiles in the board's shape: harbor pickers above, beside and below the hex rows."""
    side = {(where, hx): s for s, (where, hx) in HARBOR_PLACES.items()}
    for r, row in enumerate(HEX_ROWS):
        pad = 5 - len(row)
        if r == 0 or r == len(HEX_ROWS) - 1:  # harbors above the top row / below the bottom row
            where = "above" if r == 0 else "below"
            if r == len(HEX_ROWS) - 1:
                hex_line(row, pad, side)
            cols = st.columns([2] + ([pad] if pad else []) + [2] * len(row) + ([pad] if pad else []) + [2], wrap=False)
            for i, hx in enumerate(row):
                if (where, hx) in side:
                    harbor_tile(cols[(2 if pad else 1) + i], side[(where, hx)])
            if r == 0:
                hex_line(row, pad, side)
        else:
            hex_line(row, pad, side)


def hex_line(row, pad, side):
    cols = st.columns([2] + ([pad] if pad else []) + [2] * len(row) + ([pad] if pad else []) + [2], wrap=False)
    first = 2 if pad else 1
    if ("left", row[0]) in side:
        harbor_tile(cols[0], side[("left", row[0])])
    if ("right", row[-1]) in side:
        harbor_tile(cols[-1], side[("right", row[-1])])
    for i, hx in enumerate(row):
        hex_tile(cols[first + i], hx)


def reference_stamp() -> tuple[str, float]:
    """Where the reference is and when it was saved: a rebuilt reference is loaded again."""
    path = reference_dir() / "reference.json"
    return str(path), path.stat().st_mtime


@st.cache_resource
def reference(stamp: tuple[str, float]):
    return load_reference()


@st.cache_data(show_spinner="Reading the board...")
def cached_routes(terrains: str, numbers: str, harbors: str, seat: int, placed: tuple[int, ...],
                  stamp: tuple[str, float]):
    ref, meta = reference(stamp)
    return routes_for(board_from_text(terrains, numbers, harbors), seat, placed, ref, meta["cutoff"])


def produces(board, corner: int) -> str:
    return ", ".join(f"{t} {n}" for t, n in spot(board, corner).tiles if n is not None) or "nothing"


def opening_facts(board, corners) -> str:
    """Wheat, the board's scarcest resource (ties listed) and harbors, for an opening."""
    have = {r for c in corners for r in spot(board, c).pips_by_resource}
    totals = resource_pips(board)
    low = min(totals.values())
    scarce = [r for r, v in totals.items() if v == low]
    harbors = [f"{'3:1' if board.harbor_at(c) == '3:1' else '2:1 ' + board.harbor_at(c)} at spot {c}"
               for c in corners if board.harbor_at(c)]
    return (f"Wheat: {'yes' if 'wheat' in have else 'no'}. The scarcest resource on this board "
            f"({' and '.join(scarce)}, {low} pips): {'yes' if have & set(scarce) else 'no'}. "
            f"Harbor: {', '.join(harbors) if harbors else 'none'}.")


def spots_text(corners, marked: int, offset: int = 0) -> str:
    """Spots with "(marked)" or "(likely)": picks before `marked` came from Eyal's marks."""
    return ", ".join(f"{c} ({'marked' if offset + i < marked else 'likely'})" for i, c in enumerate(corners)) or "none"


def round_text(r) -> str:
    return "n/a" if r is None else f"round {r}"


def show_route(col, board, route, opts, rank_ok: bool, seat_line: str):
    p = route.plan
    with col:
        st.subheader(route.group.capitalize())
        if rank_ok:
            st.markdown(f"**{route.label.capitalize()}**")
            st.markdown(f"Look-alikes won **{pct(route.rate)}** ({pct(route.lo)} to {pct(route.hi)}): "
                        f"{route.n:,} bot players with an opening like this, {route.wins} winners. "
                        f"{pct(route.group_share)} of those winners went this way.")
            st.caption(seat_line)
        if route.thin:
            st.markdown("⚠️ Thin evidence: " + "; ".join(route.thin_reasons) + ".")
        st.markdown(f"**Opening:** spots **{route.first}** ({produces(board, route.first)}) and "
                    f"**{route.second}** ({produces(board, route.second)}). "
                    + opening_facts(board, (route.first, route.second)))
        if route.between:
            s1 = len(opts.before) + 1
            st.markdown(f"Between your two picks, others take: {spots_text(route.between, opts.marked, s1)}.")
        if p.get("winners", 0) == 0:
            st.markdown("No winning look-alikes went this way, so there is no plan to read.")
        else:
            st.markdown(f"**Early game:** third settlement around {round_text(p['third_settlement_round'])}, "
                        f"first city around {round_text(p['first_city_round'])}; "
                        f"{pct(p['settlement_first_share'])} of these winners built the settlement first.")
            dev = (f"{pct(p['dev_card_share'])} of these winners bought a development card (their first around "
                   f"{round_text(p['first_dev_round'])})" if p["dev_card_share"] > 0
                   else "none of these winners bought a development card")
            st.markdown(f"**Mid game:** {dev}; 7 points around {round_text(p['seven_points_round'])}.")
            st.markdown(f"**Late game, how they won:** at the end {p['settlements']:.0f} settlements, "
                        f"{p['cities']:.0f} cities, {p['dev_bought']:.0f} development cards (medians); "
                        f"Longest Road {pct(p['longest_road_share'])}, Largest Army {pct(p['largest_army_share'])}, "
                        f"a victory point card {pct(p['vp_card_share'])}; 10 points around "
                        f"{round_text(p['ten_points_round'])}.")
            if p["trade_for"]:
                items = [f"{t['resource']} (this board has {t['board_pips']} pips of it, typical "
                         f"{t['typical']:.1f}; its 2:1 harbor serves spots {t['harbor_corners'][0]} and "
                         f"{t['harbor_corners'][1]})" for t in p["trade_for"]]
                st.markdown("**Trade for:** " + "; ".join(items) + ".")
            else:
                st.markdown("**Trade for:** these winners took in no resource on balance.")
            st.caption(f"From {p['winners']} winning look-alikes who went this way.")
        near = {s.corner: s for own in (route.first, route.second) for s in p.get("head_for", {}).get(own, [])}
        heads = [f"{s.corner} ({s.pips} pips)" for s in sorted(near.values(), key=lambda s: (-s.pips, s.corner))]
        if heads:
            st.markdown("**Spots to head for** (2 roads away, still open after the draft): " + ", ".join(heads) + ".")
        st.caption("Bot games. A pattern among winners with similar openings, not a promise: "
                   "an early city partly means lucky dice. A round is one turn for every player.")


# --- The page --------------------------------------------------------------------------

st.title("Strategizer")
st.caption("Enter the board, your seat and the draft so far: 3 routes in seconds, read from 8,000 recorded "
           "bot games (not people).")

q1, q2, q3 = st.columns([3, 1, 1], vertical_alignment="bottom")
q1.selectbox("Quick fill (for study and testing)", QUICK, key="quick")
q2.button("Load", key="load", on_click=load_board)
q3.button("Clear", key="clear", on_click=clear_board)

left, right = st.columns([3, 2])
# Streamlit keeps every column at least 8rem wide; inside the board, let them shrink so the hex shape fits
st.html("<style>.st-key-board [data-testid='stColumn'] {min-width: 0 !important;} "
        ".st-key-board button {padding-left: 2px; padding-right: 2px;}</style>")
with left:
    st.markdown("**The board:** click a hex, pick its terrain and number; click each ⚓ to pick its harbor type.")
    with st.container(key="board"):
        board_rows()
    if spiral_layout():
        st.button("Fill the other numbers from the spiral (Colonist's normal map)", key="fill_spiral",
                  on_click=fill_from_spiral, help="Your numbers so far fit exactly one of the 12 official layouts.")
    else:
        st.caption("On Colonist's normal map, enter the desert and 2 or 3 numbers: a button appears to fill the rest.")
board, problems = board_from_inputs([ss[f"t{h}"] for h in range(19)], [ss[f"n{h}"] for h in range(19)],
                                    [ss[f"h{s}"] for s in range(9)])

s1c, s2c = st.columns([1, 3])
seat = s1c.radio("Your seat", [1, 2, 3, 4], horizontal=True, key="seat")
placed = s2c.multiselect("The draft so far: spot numbers in the order they were placed (yours included)",
                         list(range(54)), key="placed", max_selections=8,
                         help="Spot numbers are on the drawing. Leave empty before the draft starts.")
draft_problems = check_placed(placed)

if problems:
    with right:
        st.warning("Not a complete board yet:\n\n" + "\n".join(f"- {p}" for p in problems))
    st.stop()
if draft_problems:
    st.warning("The draft so far has a problem:\n\n" + "\n".join(f"- {p}" for p in draft_problems))
    st.stop()

try:
    stamp = reference_stamp()
    ref, meta = reference(stamp)
except FileNotFoundError:
    st.error("The reference data isn't built yet. Run: .venv\\Scripts\\python scripts/build_reference.py")
    st.stop()

text = board_to_text(board)
try:
    opts, routes = cached_routes(text["terrains"], text["numbers"], text["harbors"], seat, tuple(placed), stamp)
except ValueError as e:
    st.warning(f"The draft so far doesn't fit this board: {e}")
    st.stop()

rank_ok = all(meta.get("checks", {}).values()) and bool(meta.get("checks"))
if not rank_ok:
    st.warning("The ranking failed its trust check, so win rates and labels are hidden. The routes and plans "
               "still describe what winners with similar openings did.")

rate, lo, hi, n = seat_rates(ref).get(seat, (float("nan"),) * 3 + (0,))
seat_line = f"Seat {seat} wins {pct(rate)} ({pct(lo)} to {pct(hi)}) overall in these games, {n:,} players."

shown = st.radio("Show on the board", [r.group for r in routes], horizontal=True, key="shown",
                 format_func=str.capitalize)
route = next(r for r in routes if r.group == shown)
marks = {c: "taken" for c in placed}
marks.update({c: "predicted" for c in (*opts.before, *route.between) if c not in marks})
marks.update({route.first: "you", route.second: "you"})
with right:
    st.iframe(board_html(board, all_spots(board), show_spot_numbers=True, marks=marks), height="content")

st.markdown(f"**Likely taken before your first pick:** {spots_text(opts.before, opts.marked)}.")
st.info("**What these routes can't see.** Look-alikes match the opening only: not who sits next to you, your room "
        "to expand, or the robber. The \"likely\" picks come from the bots' placement, which is less pip-greedy "
        "than strong human players and ignores harbors, so real opponents may grab higher-pip spots first: mark "
        "their real picks as they happen. Harbor openings have few look-alikes, and the bots never plan around a "
        "harbor, so a harbor's worth here is a floor. Thin evidence means the look-alikes are far from the opening "
        f"(average distance above {meta['cutoff']:.1f}) or fewer than 50 of them won.")
for col, r in zip(st.columns(3), routes):
    show_route(col, board, r, opts, rank_ok, seat_line)
