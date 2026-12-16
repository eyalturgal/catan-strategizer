"""The Strategizer page, run headlessly with Streamlit's test runner (v1)."""

from pathlib import Path

from streamlit.testing.v1 import AppTest

from catan.strategizer.reference import save_reference
from conftest import make_reference

PAGE = str(Path(__file__).resolve().parents[1] / "app" / "pages" / "strategizer.py")


def page_text(at) -> str:
    parts = []
    for kind in ("markdown", "subheader", "caption", "info", "warning", "error", "success", "title"):
        parts += [str(e.value) for e in getattr(at, kind)]
    return " ".join(parts).lower()


def loaded(tmp_path, monkeypatch, meta=None):
    save_reference(make_reference(), meta or {"cutoff": 1e9, "checks": {"held_out": True, "within_game": True}},
                   root=tmp_path)
    monkeypatch.setenv("CATAN_DATA_ROOT", str(tmp_path))
    at = AppTest.from_file(PAGE, default_timeout=120).run()
    at.selectbox(key="quick").set_value("Colonist screenshot 1")
    at.button(key="load").click().run()
    return at


def test_page_shows_three_routes_for_a_loaded_board(tmp_path, monkeypatch):
    at = loaded(tmp_path, monkeypatch)
    assert not at.exception
    text = page_text(at)
    for words in ("cities first", "roads and settlements", "development cards", "bot games", "won", "round"):
        assert words in text, words


def test_page_lists_problems_and_no_routes_for_an_incomplete_board(tmp_path, monkeypatch):
    at = loaded(tmp_path, monkeypatch)
    at.session_state["t0"] = None
    at.run()
    assert not at.exception
    text = page_text(at)
    assert "still needs a terrain" in text and "cities first" not in text


def test_page_hides_rankings_when_a_check_failed(tmp_path, monkeypatch):
    at = loaded(tmp_path, monkeypatch, {"cutoff": 1e9, "checks": {"held_out": False}})
    assert not at.exception
    text = page_text(at)
    assert "failed its trust check" in text and "cities first" in text
    for hidden in ("won ", "tied with the best", "clearly behind", "best route"):
        assert hidden not in text, hidden


def test_spiral_button_fills_the_numbers(tmp_path, monkeypatch):
    at = loaded(tmp_path, monkeypatch)
    keep = [h for h in range(19) if at.session_state[f"n{h}"] is not None][:3]
    for h in range(19):
        if h not in keep:
            at.session_state[f"n{h}"] = None
    at.run()
    assert "still need a number" in page_text(at)
    at.button(key="fill_spiral").click().run()
    assert not at.exception
    text = page_text(at)
    assert "still need" not in text and "cities first" in text


def test_page_states_its_limits_and_the_opening_facts(tmp_path, monkeypatch):
    at = loaded(tmp_path, monkeypatch)
    text = page_text(at)
    for words in ("opening only", "ignores harbors", "floor", "scarcest", "wheat"):
        assert words in text, words


def test_loading_a_board_clears_the_old_marks(tmp_path, monkeypatch):
    at = loaded(tmp_path, monkeypatch)
    at.multiselect(key="placed").set_value([36]).run()
    at.selectbox(key="quick").set_value("Colonist screenshot 2")
    at.button(key="load").click().run()
    assert at.multiselect(key="placed").value == []
