"""Do Catanatron's built-in bots ever accept a trade from another player?

Backs the 2026-12-07 trade findings in docs/FINDINGS.md and docs/TRADING.md.
Run from the project folder, for example:

    .venv\\Scripts\\python scripts/bot_trade_test.py data/sim/benchmarks/trade_F_fair.json 100 20 fair F

Arguments: output file, first seed, number of games, offer style, bot code
of the three responders.

A test bot (the "offerer") plays like Catanatron's value-function bot, but
once per turn, after rolling, it offers a trade to the table: it gives away
the resource it holds most of and asks for one it has none of.
  fair:     1 card for 1 card
  generous: 2 cards for 1 card (good for whoever accepts)
If anyone accepts, it confirms with the first one. The script counts how the
responders answer, and how often the engine asks the offerer to answer its
own offer (an engine bug found 2026-12-07).

Note: AlphaBeta, Same-Turn AlphaBeta and MCTS bots crash when offered a trade
("Unknown ActionType REJECT_TRADE"), so they can't be tested this way.
"""

import contextlib
import io
import json
import os
import subprocess
import sys
from collections import Counter
from pathlib import Path


# Catanatron's bots break ties by the order of some internal sets, and Python
# shuffles that order between runs unless PYTHONHASHSEED is fixed. With it fixed,
# the same seed replays exactly the same game (checked 2026-12-07). So the
# script restarts itself once with PYTHONHASHSEED=0 if it isn't set.
if os.environ.get("PYTHONHASHSEED") != "0":
    sys.exit(subprocess.call([sys.executable, *sys.argv], env={**os.environ, "PYTHONHASHSEED": "0"}))

from catanatron import Action, ActionType, Color, Game
from catanatron.models.enums import ActionPrompt
from catanatron.players import register_builtins
from catanatron.players.value import ValueFunctionPlayer
from catanatron.registry import REGISTRY
from catanatron.state_functions import get_player_freqdeck, player_has_rolled

register_builtins()
TRADE_ACTIONS = {
    ActionType.OFFER_TRADE,
    ActionType.ACCEPT_TRADE,
    ActionType.REJECT_TRADE,
    ActionType.CONFIRM_TRADE,
    ActionType.CANCEL_TRADE,
}


class Offerer(ValueFunctionPlayer):
    """The value-function bot, plus one trade offer per turn."""

    style = "fair"

    def before(self, game):
        self.offered_turn = None
        self.asked_own_offer = 0

    def decide(self, game, playable_actions):
        state = game.state
        if state.current_prompt == ActionPrompt.DECIDE_TRADE:
            self.asked_own_offer += 1  # the engine asks us about our own offer
        if state.current_prompt == ActionPrompt.DECIDE_ACCEPTEES:
            confirms = [a for a in playable_actions if a.action_type == ActionType.CONFIRM_TRADE]
            return confirms[0] if confirms else playable_actions[0]
        if (
            state.current_prompt == ActionPrompt.PLAY_TURN
            and player_has_rolled(state, self.color)
            and self.offered_turn != state.num_turns
        ):
            self.offered_turn = state.num_turns
            hand = get_player_freqdeck(state, self.color)
            give = max(range(5), key=lambda i: hand[i])
            n_give = 1 if self.style == "fair" else 2
            missing = [i for i in range(5) if hand[i] == 0 and i != give]
            if hand[give] >= n_give and missing:
                ask = state.random.choice(missing)
                value = [0] * 10  # 5 counts given, then 5 counts asked
                value[give] = n_give
                value[5 + ask] = 1
                return Action(self.color, ActionType.OFFER_TRADE, tuple(value))
        return super().decide(game, playable_actions)


def main():
    out = Path(sys.argv[1])
    first_seed, num_games, style, spec = int(sys.argv[2]), int(sys.argv[3]), sys.argv[4], sys.argv[5]
    totals = Counter()
    asked_own = 0
    for i in range(num_games):
        offerer = Offerer(Color.RED)
        offerer.style = style
        others = [REGISTRY.build(spec, c) for c in (Color.BLUE, Color.ORANGE, Color.WHITE)]
        game = Game([offerer, *others], seed=first_seed + i)
        with contextlib.redirect_stdout(io.StringIO()):
            game.play()
        asked_own += offerer.asked_own_offer
        for record in game.state.action_records:
            kind = record.action.action_type
            if kind in TRADE_ACTIONS:
                who = "offerer" if record.action.color == Color.RED else "responders"
                totals[f"{kind.value} by {who}"] += 1
        totals["games"] += 1
    result = {"style": style, "responders": spec, **totals, "offerer asked about own offer": asked_own}
    out.parent.mkdir(parents=True, exist_ok=True)
    out.write_text(json.dumps(result, indent=1))
    print(json.dumps(result))


if __name__ == "__main__":
    main()
