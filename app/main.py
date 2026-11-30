"""Catan Strategizer app: look at a board and what every spot produces.

Run with:  .venv\\Scripts\\python -m streamlit run app/main.py
"""

import random

import pandas as pd
import streamlit as st
from board_svg import best_spot_ids, board_html

from catan.board.board import RESOURCES, TILE_COUNTS
from catan.board.dice import NUMBER_TOKENS, pips, roll_counts, roll_probability
from catan.board.examples import COLONIST_BOARDS, EXAMPLE_BOARD
from catan.board.generate import CORNER_NAMES, find_spiral, generate_board
from catan.board.production import all_spots, resource_pips

st.set_page_config(page_title="Catan Strategizer", page_icon="🎲", layout="wide")

# The average number token is worth 58 / 18 = 3.2 pips.
AVERAGE_TOKEN_PIPS = sum(pips(n) for n in NUMBER_TOKENS) / len(NUMBER_TOKENS)
BOARD_CHOICES = ["Random Colonist board", "Example board"] + [
    f"Colonist screenshot {i}" for i in range(1, len(COLONIST_BOARDS) + 1)
]


def new_seed():
    st.session_state.seed = random.randrange(1_000_000)


def touches(spot):
    return " · ".join("desert" if n is None else f"{t} {n}" for t, n in spot.tiles)


def harbor_label(harbor):
    if harbor is None:
        return ""
    return "3:1 any" if harbor == "3:1" else f"2:1 {harbor}"


def spot_table(spots):
    return pd.DataFrame(
        [
            {
                "Spot": s.corner,
                "Pips": s.pips,
                "Cards per roll": round(s.cards_per_roll, 2),
                "Touches": touches(s),
                "Harbor": harbor_label(s.harbor),
            }
            for s in spots
        ]
    )


def scarcity_table(board):
    totals = resource_pips(board)
    rows = []
    for resource in RESOURCES:
        hexes = TILE_COUNTS[resource]
        typical = hexes * AVERAGE_TOKEN_PIPS
        rows.append(
            {
                "Resource": resource,
                "Hexes": hexes,
                "Pips": totals[resource],
                "Typical for that many hexes": round(typical, 1),
                "Difference": round(totals[resource] - typical, 1),
            }
        )
    return pd.DataFrame(rows)


if "seed" not in st.session_state:
    new_seed()

st.title("Catan Strategizer")
st.caption(
    "Phase 1: the board model. Everything on this page comes from the board itself "
    "and the dice odds. No game data yet."
)

# One row of controls, above everything they affect.
c1, c2, c3, c4 = st.columns([2.2, 1.3, 1.6, 1.4])
choice = c1.selectbox("Board", BOARD_CHOICES)
is_random = choice == BOARD_CHOICES[0]
seed = c2.number_input(
    "Seed", min_value=0, max_value=999_999, step=1, key="seed", disabled=not is_random,
    help="Same seed, same board. Note a seed to come back to a board later.",
)
c2.button("New random board", on_click=new_seed, disabled=not is_random)
numbers_mode = c3.radio(
    "Numbers", ["Spiral (Colonist's normal map)", "Random (Colonist's Base Random map)"],
    disabled=not is_random,
)
show_ids = c4.checkbox("Show spot numbers", help="Label every spot with its number, to match the tables.")

if is_random:
    placement = "spiral" if numbers_mode.startswith("Spiral") else "random"
    board = generate_board(seed=int(seed), number_placement=placement)
elif choice == "Example board":
    board = EXAMPLE_BOARD
else:
    board = COLONIST_BOARDS[f"board{choice.rsplit(' ', 1)[1]}"]

spots = all_spots(board)
best = best_spot_ids(spots)

left, right = st.columns([3, 2])
with left:
    # Our own generated page (never user input), shown in a frame sized to fit it.
    st.iframe(board_html(board, spots, show_spot_numbers=show_ids), height="content")
    spiral = find_spiral(board)
    if spiral:
        corner, clockwise = spiral
        st.caption(
            f"Numbers follow the official spiral, starting at the {CORNER_NAMES[corner]} "
            f"corner, going {'clockwise' if clockwise else 'counterclockwise'}."
        )
    else:
        st.caption("Numbers don't follow the official spiral (random numbers, or a made-up board).")

with right:
    st.subheader("Best spots by production")
    ranked = sorted(spots, key=lambda s: (-s.pips, s.corner))
    st.dataframe(spot_table(ranked[:10]), hide_index=True)
    st.caption(
        "Pips = how many of the 36 ways two dice can land pay this spot. "
        "Production only: resource mix, harbors and room to expand come later."
    )

    st.subheader("Scarcity")
    st.dataframe(scarcity_table(board), hide_index=True)
    st.caption(
        f"Typical = hexes x {AVERAGE_TOKEN_PIPS:.1f} pips (the average number token). "
        "Below typical means scarcer than usual on this board: harder to get, worth more "
        "in trades. The five always add up to 58."
    )

with st.expander("All 54 spots"):
    st.dataframe(spot_table(ranked), hide_index=True)

with st.expander("Check it yourself"):
    st.markdown(
        "1. Tick **Show spot numbers**.\n"
        "2. Pick 3 spots on the board.\n"
        "3. For each, add up the dots on the number tokens of the hexes it touches "
        "(each dot is one of the 36 ways two dice can land; the desert counts 0).\n"
        "4. Compare with the **Pips** column for that spot number."
    )

with st.expander("Dice odds"):
    st.write(
        "Two dice have 36 equally likely outcomes. Counting how many make each total "
        "gives the pips on the number tokens. A 7 has the most ways (6) but no token: "
        "it moves the robber."
    )
    rows = [
        {
            "Total": total,
            "Ways (out of 36)": ways,
            "Chance": f"{float(roll_probability(total)):.1%}",
            "Pips on token": "none (robber)" if total == 7 else str(ways),
        }
        for total, ways in roll_counts().items()
    ]
    st.dataframe(pd.DataFrame(rows), hide_index=True)
