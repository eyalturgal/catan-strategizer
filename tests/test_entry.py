"""Board entry for the Strategizer page: inputs to a legal board, with plain-word problems (v1)."""

from catan.board.examples import COLONIST_BOARDS
from catan.board.harbors import HARBOR_SPOTS
from catan.strategizer.entry import HARBOR_PLACES, HEX_ROWS, board_from_inputs, inputs_from_board


def test_board_from_inputs_round_trip():
    b = COLONIST_BOARDS["board1"]
    built, problems = board_from_inputs(*inputs_from_board(b))
    assert problems == [] and built == b


def test_board_from_inputs_lists_missing_terrain_and_harbor():
    t, n, h = inputs_from_board(COLONIST_BOARDS["board1"])
    t[0] = None
    h[0] = None
    built, problems = board_from_inputs(t, n, h)
    assert built is None
    assert any("terrain" in p for p in problems) and any("harbor" in p for p in problems)


def test_board_from_inputs_counts_terrains_numbers_and_the_desert():
    t, n, h = inputs_from_board(COLONIST_BOARDS["board1"])
    t[t.index("brick")] = "wood"
    assert any("wood: 5 placed, a board has 4" in p for p in board_from_inputs(t, n, h)[1])
    t, n, h = inputs_from_board(COLONIST_BOARDS["board1"])
    n[t.index("desert")] = 6
    problems = board_from_inputs(t, n, h)[1]
    assert any("desert" in p for p in problems) and any("6: 3 placed, a board has 2" in p for p in problems)
    t, n, h = inputs_from_board(COLONIST_BOARDS["board1"])
    n[t.index("wood")] = None
    assert any("number" in p for p in board_from_inputs(t, n, h)[1])


def test_layout_covers_every_hex_and_harbor_once():
    assert sorted(h for row in HEX_ROWS for h in row) == list(range(19))
    assert {s: hx for s, (_, hx) in HARBOR_PLACES.items()} == {s: hx for s, (hx, _) in enumerate(HARBOR_SPOTS)}


def test_spiral_fill_completes_a_colonist_board_from_a_few_numbers():
    from catan.strategizer.entry import spiral_fill

    b = COLONIST_BOARDS["board1"]
    known = {h: b.numbers[h] for h in range(19) if b.numbers[h] is not None}
    few = dict(list(known.items())[:3])
    assert spiral_fill(b.desert, few) == b.numbers
    assert spiral_fill(b.desert, {}) is None  # 12 layouts fit: too many to choose
    wrong = {h: (5 if n != 5 else 6) for h, n in few.items()}
    assert spiral_fill(b.desert, wrong) is None or spiral_fill(b.desert, wrong) != b.numbers


def test_spiral_suggestion_needs_two_numbers():
    from catan.strategizer.entry import spiral_fill, spiral_suggestion

    b = COLONIST_BOARDS["board1"]
    t = list(b.terrains)
    # a hex whose number alone already pins one layout: one number must still not be enough
    h1 = next(h for h in range(19) if b.numbers[h] is not None and spiral_fill(b.desert, {h: b.numbers[h]}))
    one = [b.numbers[h] if h == h1 else None for h in range(19)]
    assert spiral_suggestion(t, one) is None
    h2 = next(h for h in range(19) if b.numbers[h] is not None and h != h1)
    two = [b.numbers[h] if h in (h1, h2) else None for h in range(19)]
    assert spiral_suggestion(t, two) == b.numbers
    assert spiral_suggestion(t, list(b.numbers)) is None  # nothing left to fill
