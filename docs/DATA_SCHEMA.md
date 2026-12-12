# Data Schema

What's inside our game data, and how to read it. Built up as we learn the data.

## Simulated games: the Phase 3 tables (verified 2026-12-10)

Every simulated game is recorded move by move (`src/catan/sim/recorder.py`), saved once, and summarized (`src/catan/data/`). Design: `docs/superpowers/specs/2026-12-10-phase3-game-tables-design.md`.

**A batch** is one run of `scripts/sim_batch.py`: the same 4 bots and a range of game numbers, under a name such as `F_0_4000`. Game n is fixed by n: board `generate_board(n)`, game seed 1,000,000 + n, board id `gen:n`.

**Where the files are** (never committed):
```
data/raw/sim/<batch>/<table>/part-00000.parquet   games, moves, cards, turns, deals: the record of every game, in parts of 250 games
data/processed/<batch>/<table>.parquet             players, boards, games: summaries built from the record
```

**Loading:**
```python
from catan.data import load
players = load("F_0_4000", "players")           # one batch
moves = load(["F_0_4000", "AB_F_0_100"], "moves")  # several, stacked
```
A summary table is loaded if it exists, otherwise the raw table of that name. `boards` has one row per board even across batches (gen:0 is the same board in every batch), so joining players to boards on `board_id` never counts a player twice.

**Commands:**
- `scripts/sim_batch.py <batch> <first> <count> <4 bots>`: play, record, build the summaries, check. Refuses an existing batch name unless `--overwrite`
- `scripts/build_tables.py <batch>`: rebuild the summaries and rerun the checks from the saved record, without replaying any game

**Conventions:**
- Every table has `batch`, `game_seed` (together they name one game) and `source` ("sim"; real games with full move histories would be "real")
- Players are named by **seat**, 1 to 4, the placement order (in the 1-2-3-4-4-3-2-1 setup, seat 1 places first and last). Colors are only in `games` and `players`
- Corners 0 to 53, roads 0 to 71 and hexes 0 to 18 use our own numbering (`src/catan/board/grid.py`)
- **Turn numbers:** 0 for the 16 setup moves, then 1 for the first player turn after setup, going up by 1 after every `end_turn`. So turns 1 to 4 are the first round, 5 to 8 the second, and so on
- Card names: `wood, brick, sheep, wheat, ore` and the development cards `knight, victory_point, monopoly, year_of_plenty, road_building`
- Empty means "never happened" or "doesn't apply", never 0

### Raw tables

**`games`**: one row per game.

| Column | Meaning |
|---|---|
| board_id | `gen:n` for generated boards, or a name such as `colonist:board1` |
| terrains, numbers, harbors | the board as text: 19 terrains and 19 numbers in hex order (empty on the desert), 9 harbor types in spot order. `board_from_text` in `src/catan/board/board.py` rebuilds it |
| bot_1 to bot_4, color_1 to color_4 | the bot and color in each seat. A Trader's name lists all its dials, e.g. `T(caution=1.0,push=0.5,desperation=0.5,min_value=2.0,max_offers=2,team_up=0.5,table=open)`, so every game says exactly which trading was on |
| winner_seat | seat of the winner; empty if nobody won |
| finished | false if Catanatron's 1,000-turn limit came first |
| turns | the turn the game ended in |
| rolls | dice rolls in the game |
| catanatron_version, code_version | the Catanatron commit and our own git commit the game ran on |
| vps_to_win, discard_limit, friendly_robber | the rules: 10, 7, false |

**`moves`**: one row per move, in order (about 400 per game).

| Column | Meaning |
|---|---|
| move | 0, 1, 2 ... within the game |
| turn, phase | turn number (above); "setup" or "play" |
| seat | who made the move. On a 7, players discarding are not the player whose turn it is |
| type | Catanatron's move name in lowercase: `roll`, `build_settlement`, `build_city`, `build_road`, `buy_development_card`, `play_knight_card`, `play_monopoly`, `play_year_of_plenty`, `play_road_building`, `move_robber`, `discard_resource`, `maritime_trade` (bank and harbor trades), `end_turn`, and from Phase 4 the player trades: `offer_trade`, `accept_trade`, `reject_trade`, `confirm_trade` (the trade happens), `cancel_trade` (nobody suitable accepted) |
| corner | where a settlement or city was built |
| road | where a road was built |
| hex, victim_seat | where the robber went, and who was robbed (empty if nobody) |
| card | the card stolen (`move_robber`), discarded, bought, named for Monopoly, or taken with Year of Plenty (two names, comma-joined) |
| die_1, die_2 | the dice, on `roll` moves |
| give, give_count, get | bank and harbor trades: give_count of give (4, 3 or 2) for 1 of get |
| trade_give, trade_get | player trades (Phase 4), always from the **offerer's** side: the cards the offerer gives and asks for, comma-joined, e.g. `ore` and `brick,brick`. Filled on `offer_trade`, `accept_trade`, `reject_trade` and `confirm_trade` (on an accept or reject, `seat` is the player answering) |
| partner_seat | on `confirm_trade`: the player who traded with the offerer |

A player trade in the record: one `offer_trade`, then one answer from each other player (`accept_trade` or `reject_trade`), then `confirm_trade` or `cancel_trade` by the offerer. Because of an engine bug, the offerer is often also asked about its own offer and rejects it (`TRADING.md` 7a): count those rejections out when measuring how often offers are accepted.

**`cards`**: one row per change to one player's hand. Read from the game's hands before and after each move, so it covers every source the same way.

| Column | Meaning |
|---|---|
| move | the move that caused it (join with `moves` on batch, game_seed, move to see why) |
| seat, card, change | whose hand, which card, how many (+2, -1 ...) |

Examples: cards from the dice are the gains on `roll` moves. A city is -3 ore and -2 wheat on its `build_city` move. Buying a development card is -1 sheep, -1 wheat, -1 ore and +1 of the card.

**`turns`**: one row per player at the end of every turn, plus one `final` row per player when the game ends.

| Column | Meaning |
|---|---|
| turn, final | the turn; true on the 4 rows taken when the game ended |
| points, visible_points | points including hidden victory point cards; points the table can see |
| settlements, cities, roads | pieces on the board |
| road_length | the player's longest road |
| longest_road, largest_army | true if the player holds it |
| knights_played | knights played so far |
| cards_in_hand, dev_cards_in_hand | resource cards and development cards held |

**`deals`** (Phase 4 part 2): robber deals, one row per event. Empty for games without deals, and for batches saved before deals existed.

| Column | Meaning |
|---|---|
| move, turn | the move the event happened on: a post, its answers and the robber player's promise on the robber move; a payment on the agreer's answer to the payment offer; promises that lapsed at the end of the game on the last move |
| event | `post` (the robber player posts a deal), `answer` (a player answers it), `spare` (the robber player's promise to spare the agreer), `pay` (the card the agreer owes), `favor` (the agreer's favor on its next robber move), `grudge` (a cheated player's grudge) |
| deal | `no_block_card`, `no_steal_card`, `no_block_favor`, `no_steal_favor` (empty on grudges) |
| seat | who: the poster, the answerer, or the player whose promise it was (the robber player on `spare`, the agreer on `pay` and `favor`), or the cheated player on `grudge` |
| partner_seat | the other side: the poster on `answer`, the agreer on `spare`, the robber player on `pay` and `favor`, the cheater on `grudge` |
| card, card_given | the card asked for, and the card the robber player gives for it (on `pay`) |
| hex | the robber's hex (on `spare`, and on `no_steal` posts) |
| result | `agreed` or `declined` (answers); `kept`, `broken`, `could_not_pay` (the agreer no longer held the card) or `lapsed` (the game ended first, or no move could keep the promise); `short` or `long` (grudges) |

### Summary tables

**`players`**: one row per player per game.

| Columns | Meaning |
|---|---|
| seat, color, bot, won, points, rolls, sevens | who, and how it ended. rolls and sevens are per game |
| start_corner_1, start_corner_2 | the two setup settlements, in the order placed |
| start_pips, pips_wood ... pips_ore, start_harbors | production of the two starting spots, and the harbors they touch (Phase 2's columns, same meaning) |
| start_numbers, start_resources | how many different numbers and resources the two spots touch |
| start_hand | the cards from the second settlement, e.g. `wood,wheat,ore` |
| settlements, cities, roads, road_length, longest_road, largest_army, knights_played | at the end of the game |
| dev_bought, vp_cards, monopoly_played, year_of_plenty_played, road_building_played | development cards bought, victory point cards held, and cards played |
| turn_third_settlement, turn_first_city, turn_first_dev | the turn of the first settlement after setup, the first city, the first development card |
| turn_5_points, turn_7_points, turn_10_points | the first turn that ended with at least that many points (hidden cards included) |
| dice_wood ... dice_ore | cards from the dice, by resource |
| bank_got_wood ..., bank_gave_wood ... | cards got from and given to the bank and harbors, by resource |
| trades_4to1, trades_3to1, trades_2to1 | bank and harbor trades, by rate |
| trades_offered, trades_made | player trades (Phase 4): offers this player made, and trades that went through with this player on either side |
| player_got_wood ..., player_gave_wood ... | cards got from and given to other players in trades, by resource |
| stolen, robbed, discarded, monopoly_got | cards stolen with the robber, stolen from this player, discarded on 7s, and taken with Monopoly |
| deals_posted, deals_agreed | robber deals (Phase 4 part 2): deals this player posted, and posts it agreed to |
| promises_kept, promises_broken | this player's own promises (sparing someone as the robber player; paying or returning a favor as the agreer), kept or broken |
| deal_cards_got, deal_cards_paid, deal_trades | cards collected as the robber player, cards paid as the agreer, and payments on either side. Payments are player trades too, so they are inside `trades_made`: subtract `deal_trades` for ordinary trades |

**`boards`**: one row per board: the board as text, `pips_<resource>` (they add up to 58), `scarcest` (the resource or resources with the fewest pips), `desert` (its hex).

**`games`**: the raw `games` row plus `sevens` and `winner_bot`.

### Checks

Every build checks the tables before saving them (`src/catan/data/checks.py`): 4 players per game; one winner with 10+ points in a finished game; card records that add up to each final hand and never go below 0; never more than the bank's 19 of a resource in players' hands; at most 5 settlements, 4 cities, 15 roads; points that add up from buildings, Longest Road, Largest Army and victory point cards; buildings that match the build moves; every move changing the cards the way the rules say (a `confirm_trade` moves exactly the traded cards between the two players, and the other trade moves change no cards); one board per board name; every starting hand matching what the board gives at the second settlement's corner (this catches corners or hexes numbered wrongly); and robber deals that add up: a kept "no block" never put the robber on the agreer's buildings, a kept "no steal" never robbed them, every kept payment is a real trade of those two cards later that turn, a player with honesty 1.0 never broke a promise, every grudge follows a promise broken to that player, a long grudge's two players never trade again, and every agreed promise ends.

---

## The 43,947-game Colonist dataset (no longer exists; kept for reference)

> **Status: unverified, and the dataset no longer exists** (search closed 2026-12-09). Everything below comes from the dataset's README (copy at github.com/OrgadYron/catan_43k_games_dataset), not from opening real files.

## The dataset in one paragraph

43,947 anonymized 4-player Colonist.io games, one JSON file per game, about 6.9 GB uncompressed. Shipped as `games.tar.gz`, which extracts to a `games/` folder. No usernames, user IDs or country codes. Player colors, every game event, and the starting board are kept.

## Top-level layout

```
data
  playerUserStates     player info (anonymized)
  playOrder            turn order, as a list of player colors, e.g. [2, 5, 3, 1]
  gameSettings         game configuration (points to win, robber rules, etc.: to be checked)
  eventHistory
    events             every game event, in order
    endGameState       final state, including the winner
    totalTurnCount     game length in turns
    initialState       the starting board
```

## Codes

**Player colors**

| Code | Color |
|---|---|
| 1 | Blue |
| 2 | Red |
| 3 | Orange |
| 4 | Brown (rare) |
| 5 | White |

**Resources**

| Code | Resource |
|---|---|
| 1 | Brick |
| 2 | Wool (sheep) |
| 3 | Grain (wheat) |
| 4 | Ore |
| 5 | Lumber (wood) |

**Event types** (in `stateChange.gameLogState`, field `text.type`)

| Type | Meaning |
|---|---|
| 4 | Building placed (settlement, road or city) |
| 11 | Resources received from a dice roll |
| 14 | Trade with the bank |
| 15 | Trade with a player |
| 20 | Development card played |
| 22 | Development card bought |
| 45 | Winner declared |
| 49 | Robber moved |
| 55 | Cards discarded (a 7 was rolled) |
| 86 | Monopoly result |

**Development cards** (`cardEnum` in event type 20)

| Code | Card |
|---|---|
| 10, 11 | Knight |
| 12 | Monopoly |
| 13 | Victory Point |
| 14 | Road Building |
| 15 | Year of Plenty |

## Board coordinates

- **Hexes:** `(x, y)`
- **Corners:** `(x, y, z)`, where `z = 0` is the hex's top corner and `z = 1` its bottom corner. Our reading (to check): each hex "owns" its top and bottom corners and shares the other four with neighbors. 19 land hexes own only 38 corners, so the other 16 of the 54 must hang off sea hexes
- **Edges:** IDs in `tileEdgeStates`

Mapping these onto our own board model is a Phase 2 task, checked on several real games before any analysis trusts it.

## Winner and points

In `data.eventHistory.endGameState.players`, keyed by color:

```json
"2": {
  "rank": 1,
  "color": 2,
  "winningPlayer": true,
  "victoryPoints": { "0": 3, "1": 2, "2": 1, "3": 1, "4": 1 }
}
```

`victoryPoints` keys: 0 settlements, 1 cities, 2 Largest Army, 3 Longest Road, 4 VP cards. The values look like counts, not points (a city or Largest Army is worth 2): to verify.

## Small dataset: `catanstats.csv` (50 games, verified)

"My Settlers of Catan Games" by Lumin, Kaggle, CC BY-NC-SA 4.0. 50 four-player games played on playcatan.com in 2014, all with the same player (the recorder). Local copy: `data/raw/catanstats50/catanstats.csv`. One row per player per game (200 rows). Column meanings from the dataset's own description on Kaggle, checked 2026-11-29:

| Column | Meaning |
|---|---|
| `gameNum` | Game number, 1 to 50 (4 rows each) |
| `player` | Starting position, 1 to 4 (1 places first) |
| `points` | Final points. The winner has 10 or more |
| `me` | 1 on the recorder's row, empty otherwise |
| `2` to `12` | How many times each total was rolled in that game (same on all 4 rows) |
| `settlement1`, `settlement2` | Each starting settlement as 3 pairs of number and resource. L lumber (wood), C clay (brick), S sheep, W wheat, O ore, D desert. Ports: 3G = 3:1 generic, 2X = 2:1 for resource X (e.g. 2L), with number 0. B is not explained in the description; it appears where a settlement touches the sea, so we treat it as "no production" |
| `production` | Cards gained from settlements and cities over the game |
| `tradeGain` | Cards gained from trades with players and the bank |
| `robberCardsGain` | Cards stolen with the robber, plus cards from non-knight development cards (Road Building counts as +4) |
| `totalGain` | The three columns above added up |
| `tradeLoss` | Cards given away in trades with players and the bank |
| `robberCardsLoss` | Cards lost to the robber, knights and opponents' Monopoly cards |
| `tribute` | Cards discarded when a 7 was rolled |
| `totalLoss` | The three loss columns added up |
| `totalAvailable` | `totalGain` minus `totalLoss` |

Note: the CSV header has the settlement columns as `settlement1` followed by 5 unnamed columns (same for `settlement2`). `scripts/catanstats50.py` renames them.

## Questions to answer when we open real files

- Which seat (1 to 4) is each color? Is `playOrder` the placement order?
- Where exactly are the opening placements, and can we tell the first settlement from the second?
- Are ports in `initialState`, and how are they positioned?
- What's in `gameSettings`, and how many games use non-classic settings?
- Are there unfinished, abandoned, or bot-filled games?
