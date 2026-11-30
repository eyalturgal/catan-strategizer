"""Random boards must look exactly like Colonist's, and be repeatable by seed."""

from collections import Counter

from catan.board.examples import COLONIST_BOARDS, EXAMPLE_BOARD
from catan.board.generate import find_spiral, generate_board, reds_touch, spiral_numbers
from catan.board.grid import HEX_COORDS

CENTER = HEX_COORDS.index((0, 0))


def ring(h):
    q, r = HEX_COORDS[h]
    return max(abs(q), abs(r), abs(q + r))  # 2 = coast, 1 = inner ring, 0 = center


def spiral_boards(n=1000):
    return [generate_board(seed=s) for s in range(n)]


# --- Repeatable -------------------------------------------------------------

def test_same_seed_same_board():
    assert generate_board(seed=42) == generate_board(seed=42)
    assert generate_board(seed=42, number_placement="random") == generate_board(
        seed=42, number_placement="random"
    )


def test_different_seeds_different_boards():
    assert len({generate_board(seed=s) for s in range(200)}) == 200


# --- The Colonist structure ------------------------------------------------------

def test_every_spiral_board_has_colonist_structure():
    # Building a Board already checks tiles, tokens and harbors.
    for board in spiral_boards():
        reds = [h for h, n in enumerate(board.numbers) if n in (6, 8)]
        assert sorted(ring(h) for h in reds) == [1, 2, 2, 2]  # 3 on the coast, 1 inside
        assert not reds_touch(board.numbers)
        assert board.numbers[CENTER] in (11, None)  # an 11, or the desert
        for h, n in enumerate(board.numbers):
            if n in (2, 12):
                assert ring(h) == 2
        assert find_spiral(board) is not None


def test_all_12_spiral_setups_and_all_desert_spots_happen():
    boards = spiral_boards(2000)
    assert len({find_spiral(b) for b in boards}) == 12
    assert {b.desert for b in boards} == set(range(19))


def test_harbor_types_really_get_shuffled():
    seen = {(spot, kind) for b in spiral_boards(500) for spot, kind in enumerate(b.harbors)}
    assert len(seen) == 9 * 6  # every type shows up on every spot


def test_spiral_start_is_roughly_even():
    counts = Counter(find_spiral(b) for b in spiral_boards(2400))
    assert all(130 < c < 270 for c in counts.values())  # about 200 each of 12


# --- Real Colonist boards --------------------------------------------------------

def test_the_screenshot_boards_are_spiral_boards():
    # (corner, clockwise): corner 3 is the left corner, 1 the upper right, 2 the upper left.
    found = {name: find_spiral(board) for name, board in COLONIST_BOARDS.items()}
    assert found == {
        "board1": (3, True),
        "board2": (3, True),
        "board3": (1, True),
        "board4": (3, False),
        "board5": (2, False),
    }


def test_made_up_board_is_not_a_spiral_board():
    assert find_spiral(EXAMPLE_BOARD) is None


def test_spiral_numbers_skip_the_desert():
    numbers = spiral_numbers(desert=9, corner=0, clockwise=False)
    assert numbers[9] is None
    assert sorted(n for n in numbers if n is not None) == sorted(
        [5, 2, 6, 3, 8, 10, 9, 12, 11, 4, 8, 10, 9, 4, 5, 6, 3, 11]
    )


# --- The random option ------------------------------------------------------------

def test_random_numbers_never_put_reds_together():
    for s in range(500):
        board = generate_board(seed=s, number_placement="random")
        assert not reds_touch(board.numbers)


def test_random_numbers_are_almost_never_a_spiral():
    boards = [generate_board(seed=s, number_placement="random") for s in range(300)]
    assert sum(find_spiral(b) is not None for b in boards) == 0
