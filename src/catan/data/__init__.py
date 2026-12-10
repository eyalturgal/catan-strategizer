"""Game tables: saving simulated games and loading them back (Phase 3).

    from catan.data import load
    players = load("F_0_4000", "players")
"""

from catan.data.store import load

__all__ = ["load"]
