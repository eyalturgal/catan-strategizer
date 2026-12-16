# Catan Strategizer

A personal learning project: a tool that reads a classic 4-player Catan board, explains what kind of board it is, recommends opening settlements and a strategy for a given seat, and shows the evidence behind every recommendation (probability math, real game data, and simulation).

It's a teacher, not an autopilot. See `docs/PROJECT_BRIEF.md` for the full idea and `ROADMAP.md` for where it stands.

## How it runs

Everything runs on your own computer. The interface is a Streamlit app: one command opens it as a page in your browser. There's no hosting for v1.

## First-time setup (Windows, PowerShell)

From the project folder:

```powershell
python -m venv .venv
.venv\Scripts\python -m pip install -r requirements.txt
```

The first line makes a private Python environment for this project in `.venv/` (like `node_modules`, it's never committed). The second installs the libraries listed in `requirements.txt` (like `package.json`), plus the project's own code. One of them, the Catanatron simulator, is installed straight from GitHub, so Git must be installed.

## Working on another computer

The full project lives on GitHub, so any computer with Python 3.12 and Git can work on it.

First time on that computer (in PowerShell, from the folder you want the project in):

```powershell
git clone https://github.com/eyalturgal/catan-strategizer.git
cd catan-strategizer
python -m venv .venv
.venv\Scripts\python -m pip install -r requirements.txt
```

Every time after that, before starting work, get the latest from GitHub:

```powershell
git pull
```

And before stopping, make sure your work is pushed (Claude pushes after every step). On a Mac, use `.venv/bin/python` instead of `.venv\Scripts\python`.

## Everyday commands

Run the tests:

```powershell
.venv\Scripts\python -m pytest
```

Open the app (it opens in your browser; press Ctrl+C in the terminal to stop it). It shows a random Colonist-style board, the example board, or one of the real Colonist boards from screenshots, with what every spot produces: hover a spot for details.

```powershell
.venv\Scripts\python -m streamlit run app/main.py
```

The **Strategizer** page (in the app's sidebar): click in a board (or load one of the screenshot boards; on Colonist's normal map enter the desert and 2 numbers, then press the button that fills the rest from the spiral), pick your seat, mark the spots taken so far, and get 3 routes with their plans. It needs the reference table, built once from the saved games (about 30 seconds):

```powershell
.venv\Scripts\python scripts/build_reference.py T_0_4000 T_4000_8000 --gate1 data/sim/gate1_Thuman_0_3000.parquet
```

Play a batch of simulated games and build their tables (here: 4,000 games, 4 F bots, about 17 minutes on a 12-core computer). The tables are described in `docs/DATA_SCHEMA.md`:

```powershell
.venv\Scripts\python scripts/sim_batch.py F_0_4000 0 4000 F F F F
```

Rebuild a batch's summary tables without replaying its games (seconds):

```powershell
.venv\Scripts\python scripts/build_tables.py F_0_4000
```

## Data

Game data is never committed to git. It lives only on your computer:

- `data/raw/`: downloaded files, exactly as they came, and the record of every simulated game (`data/raw/sim/`)
- `data/processed/`: tables built from the raw files by this project's scripts

The main data is simulated games (Catanatron bots on Colonist-style boards). A dataset of 43,947 anonymized 4-player Colonist.io games was the original plan, for research and educational use only, but it no longer exists (search closed 2026-12-09). If it ever turns up, cite it as it asks:

```
MR. MUCHO BUCHO Game Data (2025)
43,947 anonymized 4-player Catan games
https://github.com/Catan-data/dataset
```

Other sources this project may use, credited when they are:
- [Catanatron](https://github.com/bcollazo/catanatron), an open-source Catan simulator
- [Catan Trainer](https://catantrainer.com) placement statistics ([data](https://github.com/dglass211/catan-placement-data), CC BY 4.0)

## License

The project's own code is under the MIT license (see `LICENSE`): anyone may use, change and share it, as long as the copyright notice stays with it. Data and tools it uses keep their own licenses: Catanatron is GPL-3.0 (installed separately, never copied into this repo), the 50-game Kaggle dataset is CC BY-NC-SA 4.0 (kept locally, never committed), and Catan Trainer's stats are CC BY 4.0.

## Disclaimer

Personal, non-commercial learning project. Not affiliated with CATAN GmbH, Catan Studio, or Colonist.io.
