# Data Sources

Every source of game data we know about, what it's good for, and its status. **Last checked:** 2026-11-29.

"Real players" matters: bots and humans play differently, so only human games can tell us what wins online.

## Real games

| Source | What's in it | Size | Status | Good for |
|---|---|---|---|---|
| **Colonist dataset** (github.com/Catan-data/dataset) | Full game logs: starting board, every move, winner | 43,947 four-player games, ~6.9 GB | **Offline.** Repo, release page and file all "not found" (checked 2026-11-25 and 2026-11-29). The account still exists, with no public projects | Everything. This was the main plan |
| **Copy of its README** (github.com/OrgadYron/catan_43k_games_dataset) | The dataset's description plus someone's analysis summary | No data, docs only | Online | File format (`DATA_SCHEMA.md`), claims to verify (`FINDINGS.md`) |
| **Catan Trainer stats** (github.com/dglass211/catan-placement-data) | Aggregate opening-placement stats | 431 Colonist games, self-selected | Online, CC BY 4.0 (credit "Catan Trainer") | A benchmark for our Strategizer |
| **Alex Cates blog** (alexcates.com) | Aggregate win rates for Longest Road and Largest Army | ~300 Colonist games | Online, blog post | Claims to compare against |
| **Kaggle "Settlers of Catan games"** (lumins) | Detailed logs of one group's games | 50 games | Not checked yet | Tiny practice set |
| **STAC corpus** (University of Edinburgh / IRIT) | Online Settlers games with player chat, from research | Roughly 40 to 200 games (sources differ) | Not checked yet; reported non-commercial license | Small; a different platform |
| **colonist.inpolen.nl** | Public results database fed by a Chrome extension that reads Colonist games | Unknown | Not checked. Colonist's Terms ban scraping, so check before using | Unknown |
| **Eyal's screenshots** | His own Colonist boards | Growing | Eyal has them | Checking how Colonist builds boards (`BOARD_SETUP.md`) |
| **Sources Eyal found** | A site analyzing ~50K Colonist games (lists its sources), Catanatron data and ML work, a smaller sample | ? | Waiting for links | ? |

## Simulated or synthetic

| Source | What's in it | Status | Good for |
|---|---|---|---|
| **Catanatron** (github.com/bcollazo/catanatron) | A Catan simulator with bots. We generate as many games as we want | Install from GitHub when needed | Monte Carlo simulation. Bots, not humans |
| **CatanSynth** (Hugging Face, nithinmanoj10) | 50,000 synthetic pictures of Catan boards, labeled, for training computer vision | Online, MIT license | Later: reading the board from a screenshot. No game results |

## Rules for using any source
- Check the license and terms before downloading.
- Never download from an unofficial mirror without checking with Eyal.
- Record where each file came from and when, here and in `DATA_SCHEMA.md`.
