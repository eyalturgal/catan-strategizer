"""The board drawing has every piece, and its hover details match the production math."""

import json
import re

from board_svg import best_spot_ids, board_html

from catan.board.examples import COLONIST_BOARDS, EXAMPLE_BOARD
from catan.board.production import all_spots


def page_for(board, **kwargs):
    return board_html(board, all_spots(board), **kwargs)


def test_drawing_has_every_piece():
    page = page_for(EXAMPLE_BOARD)
    assert page.count('class="hex"') == 19
    assert page.count('class="token"') == 18  # every hex but the desert
    assert page.count('class="harbor"') == 9
    assert page.count('class="spot"') == 54
    assert page.count('class="hit"') == 54


def test_hover_details_match_production():
    spots = all_spots(EXAMPLE_BOARD)
    page = board_html(EXAMPLE_BOARD, spots)
    data = json.loads(re.search(r"const SPOTS = (\{.*?\});\n", page, re.S).group(1))
    assert len(data) == 54
    for s in spots:
        assert data[str(s.corner)]["pips"] == s.pips
        assert sum(p for _, _, p in data[str(s.corner)]["tiles"]) == s.pips


def test_best_spots_include_ties():
    spots = all_spots(EXAMPLE_BOARD)
    best = best_spot_ids(spots)
    # On the example board 4 spots tie at 11 pips and several more at 10.
    assert {s.corner for s in spots if s.pips == 11} <= best
    assert all(s.pips >= 10 for s in spots if s.corner in best)


def test_dot_area_is_proportional_to_pips():
    import pytest
    from board_svg import _dot_radius

    assert _dot_radius(12) ** 2 == pytest.approx(4 * _dot_radius(3) ** 2)


def test_spot_numbers_only_when_asked():
    assert page_for(EXAMPLE_BOARD).count('class="spot-id"') == 0
    assert page_for(EXAMPLE_BOARD, show_spot_numbers=True).count('class="spot-id"') == 54


def test_every_screenshot_board_draws():
    for board in COLONIST_BOARDS.values():
        assert page_for(board).count('class="hex"') == 19


def test_marks_draw_rings_and_a_legend():
    page = page_for(EXAMPLE_BOARD, marks={3: "you", 10: "taken", 20: "predicted"})
    assert page.count('class="mark you"') == 1 and page.count('class="mark taken"') == 1
    assert page.count('class="mark predicted"') == 1
    assert "your spots" in page and "taken" in page and "likely taken" in page
    assert 'class="mark' not in page_for(EXAMPLE_BOARD)
