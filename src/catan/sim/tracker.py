"""Each bot's estimate of the other players' hands, from public information only.

On Colonist everyone sees every dice payout, build, purchase, bank or harbor
trade, player trade, discard, Monopoly and Year of Plenty. The one thing you
can't see is which card moves in a robber steal between two other players
(Eyal, 2026-12-11). So the tracker follows every hand exactly, except after
such a steal: then the victim loses one card "spread" over what they were
expected to hold, and the thief gains that same spread. Later moves sharpen
the guess: if a player spends a brick they were only 40% likely to have, the
other 60% is taken from their other cards.

Counts are kept as expected numbers of cards (floats) that always add up to
the player's real hand size, which is public. "Certain" is tracked on its own:
a player becomes unsure when a steal they took part in (and this tracker
didn't see) could have been more than one kind of card, and certain again
only when their hand is empty. Whole numbers alone don't mean certain: two
half-wood, half-brick steals add up to "1 wood, 1 brick" even when both were wood. Resource names are Catanatron's
("WOOD" ...), because the tracker works on Catanatron's game state.
"""

from catanatron import ActionType, Color

CT_RESOURCES = ("WOOD", "BRICK", "SHEEP", "WHEAT", "ORE")
_EPS = 1e-9


def _hand(state, color) -> dict[str, int]:
    i = state.color_to_index[color]
    return {r: state.player_state[f"P{i}_{r}_IN_HAND"] for r in CT_RESOURCES}


class CardTracker:
    """One player's picture of every hand. Call update(game) after every move."""

    def __init__(self, me: Color):
        self.me = me
        self._seen: dict | None = None  # the last real hands (only used through the public filter)
        self._expected: dict = {}
        self._unsure: dict = {}

    def update(self, game) -> None:
        state = game.state
        if self._seen is None:
            self._seen = {c: dict.fromkeys(CT_RESOURCES, 0) for c in state.colors}
            self._expected = {c: dict.fromkeys(CT_RESOURCES, 0.0) for c in state.colors}
            self._unsure = dict.fromkeys(state.colors, False)
        now = {c: _hand(state, c) for c in state.colors}

        record = state.action_records[-1]
        hidden = None
        if record.action.action_type == ActionType.MOVE_ROBBER and record.result is not None:
            thief, victim = record.action.color, record.action.value[1]
            if self.me not in (thief, victim):
                hidden = (thief, victim)

        for color in state.colors:
            if hidden and color in hidden:
                continue
            for r in CT_RESOURCES:
                self._expected[color][r] += now[color][r] - self._seen[color][r]
        if hidden:
            thief, victim = hidden
            spread = self._shares(victim)
            several = sum(v > _EPS for v in spread.values()) > 1
            self._unsure[thief] = self._unsure[thief] or self._unsure[victim] or several
            self._unsure[victim] = self._unsure[victim] or several
            for r in CT_RESOURCES:
                self._expected[victim][r] -= spread[r]
                self._expected[thief][r] += spread[r]

        self._seen = now
        self._expected[self.me] = {r: float(n) for r, n in now[self.me].items()}
        for color in state.colors:
            self._settle(color)
            if sum(now[color].values()) == 0:
                self._unsure[color] = False  # an empty hand is known

    def _shares(self, color) -> dict[str, float]:
        """One card spread over what this player is expected to hold."""
        held = self._expected[color]
        total = sum(v for v in held.values() if v > 0)
        if total <= _EPS:
            return {r: 1 / len(CT_RESOURCES) for r in CT_RESOURCES}
        return {r: max(held[r], 0) / total for r in CT_RESOURCES}

    def _settle(self, color) -> None:
        """No negative counts: a shortfall is taken from the player's other cards, in proportion."""
        held = self._expected[color]
        for r in CT_RESOURCES:
            if held[r] < -_EPS:
                short = -held[r]
                held[r] = 0.0
                others = {o: v for o, v in held.items() if o != r and v > _EPS}
                total = sum(others.values())
                for o, v in others.items():
                    held[o] = v - short * v / total if total > 0 else v
        for r in CT_RESOURCES:
            if abs(held[r] - round(held[r])) < _EPS:
                held[r] = float(round(held[r]))

    def expected(self, color) -> dict[str, float]:
        return dict(self._expected.get(color, dict.fromkeys(CT_RESOURCES, 0.0)))

    def is_exact(self, color) -> bool:
        """True when this player's hand is known for certain."""
        return not self._unsure.get(color, False)

    def estimate(self, color) -> dict[str, int]:
        """Whole cards: the expected counts rounded so they still add up to the hand size."""
        held = self.expected(color)
        size = round(sum(held.values()))
        whole = {r: int(max(v, 0) + _EPS) for r, v in held.items()}
        left = size - sum(whole.values())
        order = sorted(CT_RESOURCES, key=lambda r: -(held[r] - whole[r]))
        for r in order[:max(left, 0)]:
            whole[r] += 1
        return whole
