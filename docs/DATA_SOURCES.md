# Data Sources

Every source of game data we know about, what it's good for, and its status. **Last checked:** 2026-11-29; updated 2026-12-09.

"Real players" matters: bots and humans play differently, so only human games can tell us what wins online.

## Real games

| Source | What's in it | Size | Status | Good for |
|---|---|---|---|---|
| **Colonist dataset** (github.com/Catan-data/dataset) | Full game logs: starting board, every move, winner | 43,947 four-player games, ~6.9 GB | **Offline.** Repo, release page and file all "not found" (checked 2026-11-25 and 2026-11-29). The account still exists, with no public projects | Everything. This was the main plan |
| **Copy of its README** (github.com/OrgadYron/catan_43k_games_dataset) | The dataset's description plus someone's analysis summary | No data, docs only | Online | File format (`DATA_SCHEMA.md`), claims to verify (`FINDINGS.md`) |
| **Catan Trainer stats** (github.com/dglass211/catan-placement-data; live, refreshed weekly: catantrainer.com/blog/data/placement-stats.json) | Aggregate opening-placement stats: draft picks, opening mistakes and their win rates, practice boards. No single games | Live file of 2026-12-09: 761 Colonist games (691 decided), 3,296 practice boards; self-selected strong users (win 38.4%). The GitHub copy (2026-11-05, 431 games) and their write-up (647 games) are older and disagree; quote the date | Online, CC BY 4.0 (credit "Catan Trainer") | Compared with our boards and bot games, 2026-12-15 (`FINDINGS.md`, `scripts/trainer_compare.py`, their numbers typed in there). A benchmark for our Strategizer |
| **Alex Cates blog** (alexcates.com, post "Are 6s and 8s really that great", July 2024) | Production per number and how 6s and 8s relate to winning (plots only, no exact numbers) | About 400 contributed Colonist games, 152 without bots | Online. Corrected 2026-12-01: the earlier "~300 games, Longest Road and Largest Army" description came from a search summary; that post wasn't found | Claims to compare against |
| **Kaggle "My Settlers of Catan Games"** (Lumin; kaggle.com/datasets/lumins/settlers-of-catan-games) | Per player: starting position, final points, both starting settlements (numbers and resources), the game's dice-roll counts, cards gained and lost | 50 four-player games, playcatan.com, 2014, all including the same player | **Have it** (from Eyal, 2026-11-29), local in `data/raw/catanstats50/`. CC BY-NC-SA 4.0: non-commercial, credit the author. A Kaggle re-upload ("Settlers of Catan: Game Records and Statistics") is the same data | First real-data findings (`FINDINGS.md`). Columns in `DATA_SCHEMA.md` |
| **STAC corpus** (University of Edinburgh / IRIT) | Online Settlers games with player chat, from research | Roughly 40 to 200 games (sources differ) | Not checked yet; reported non-commercial license | Small; a different platform |
| **colonist.inpolen.nl** | Public results database fed by a Chrome extension that reads Colonist games | Unknown | Not checked. Colonist's Terms ban scraping, so check before using | Unknown |
| **Eyal's screenshots** | His own Colonist boards | 4 boards (2026-11-29), growing | Local in `data/raw/screenshots/`, transcribed in `src/catan/board/examples.py` | Proved Colonist uses the official setup (`BOARD_SETUP.md`). Real boards for tests |
| **GitHub topic "catan-board-game"** (from Eyal) | 48 projects: board generators, game clones, trackers, a few simulators (e.g. Lanzenbrecher, a C# simulator with AI agents; williamaredal's Catan-Simulator) and an image-recognition project | Code, no human game datasets | Scanned 2026-11-29 | Ideas and comparisons, not data |
| **The ~50K-game analysis site** Eyal mentioned | ? | ~50K games? | Link still pending | ? |
| **Unofficial copy of the 43,947-game dataset** (a mirror site, gh.r-mj.com) | Was possibly the same files as the offline original | 43,947 games? | **Gone.** Eyal OK'd a look (no download) on 2026-12-02: the address no longer exists (the domain doesn't resolve). Nothing was downloaded | Dead end |
| **Internet Archive (Wayback Machine)** copies of the original GitHub repo and its download | Possibly saved pages, and maybe the release file | ? | **Closed 2026-12-09:** Eyal: the dataset no longer exists, so the search for it ends | None |
| **Colonist chat messages** (lead) | About 200,000 Colonist chat messages, used to fine-tune language models in a 2025 Leiden bachelor thesis | ~200,000 messages | Source not stated in the thesis; not checked | Possibly human trading behavior, if the source can be found and its terms allow use |

## Simulated or synthetic

| Source | What's in it | Status | Good for |
|---|---|---|---|
| **Catanatron** (github.com/bcollazo/catanatron; docs.catanatron.com, page "Data and Machine Learning", from Eyal) | A full Catan simulator with bots (from random up to AlphaBeta search). Uses the official spiral for numbers by default. Its command line saves games as CSV or Parquet files: one row per moment of the game (the full state), plus the action taken and rewards. Optional board "images" for machine learning, and a Gymnasium interface for reinforcement learning | **Installed 2026-12-07** from GitHub, version 3.3.0, pinned to one commit in `requirements.txt`. License GPL-3.0, compatible with our MIT license (`DECISIONS.md`). What its bots can and can't do: `FINDINGS.md` and `TRADING.md` 7a | The main source of data if no big human dataset turns up. Bots, not humans |
| **CatanSynth** (Hugging Face, nithinmanoj10) | 50,000 synthetic pictures of Catan boards, labeled, for training computer vision | Online, MIT license | Later: reading the board from a screenshot. No game results |

## Rules for using any source
- Check the license and terms before downloading.
- Never download from an unofficial mirror without checking with Eyal.
- Record where each file came from and when, here and in `DATA_SCHEMA.md`.
