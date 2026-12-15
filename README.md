# Project X18: The Decision Score

Cricket usually judges a decision by its result. Project X18 aims to judge the **decision itself**, using only what was known before it was made, and to keep that separate from **execution** (did the players carry out the plan?) and **luck** (how much was outside anyone's control?).

The first decision type is **bowling changes** ("which bowler bowls the next over?"), built on public IPL ball-by-ball data.

> **Status: work in progress.** The data pipeline, outcome model and simulator are built and tested. The win-probability model is built but not yet well calibrated. The Decision Score engine itself is not built yet, so the dashboard still shows hand-written demo data. See [Project status](#project-status).

---

## What is in this repository

| Part | What it is |
|---|---|
| `frontend/` | React + Vite + Tailwind dashboard: overview, match review, decision detail, post-match report, season decision memory |
| `backend/app.py`, `models.py`, `exports.py`, `seed.py` | Flask + SQLite API for the dashboard, with CSV, Excel and PDF exports. `seed.py` holds **demo data** |
| `backend/engine/` | The scoring engine: data ingest, state reconstruction, outcome model, simulator, win probability |
| `backend/tests/` | Automated tests (pytest) |
| `Project X18 — The Decision Score.pdf` | Concept, strategy and build plan |

### How the engine fits together

```
Cricsheet data -> ball-outcome model -> simulator -> win probability -> Decision Score
   (Phase 1)         (Phase 2)          (Phase 3)       (Phase 4)         (Phase 5)
```

1. **Ingest and state** (`ingest.py`, `state.py`): loads IPL matches into SQLite and rebuilds the exact match situation before any ball, using only earlier deliveries.
2. **Outcome model** (`outcome_model.py`): probability of a dot, 1, 2, 3, 4, 6, wicket, wide or no-ball for a given bowler, batter and situation. Compares a league average, a Bayesian matchup table and gradient boosting, and keeps the best on held-out seasons.
3. **Simulator** (`simulator.py`): Monte Carlo simulation of an over or the rest of an innings, enforcing the 4-over cap, no consecutive overs, extras, wickets, strike rotation and chase targets.
4. **Win probability** (`winprob.py`): win chance for a chase situation, used to compare bowler options.
5. **Decision Score** (not built yet): simulate the chosen bowler and every legal alternative, compare win probability, and report decision quality, luck and confidence.

---

## Quick start

### Requirements

- Python 3.11 or newer
- Node.js 18 or newer
- Git

### 1. Backend

```bash
cd backend
python -m venv venv

# Windows (PowerShell)
.\venv\Scripts\python.exe -m pip install -r requirements.txt
# macOS / Linux
./venv/bin/python -m pip install -r requirements.txt

# start the API on http://127.0.0.1:5000
.\venv\Scripts\python.exe app.py        # Windows
./venv/bin/python app.py                # macOS / Linux
```

On first run the app creates `backend/project_x18.db` and loads the demo matches.

### 2. Frontend

```bash
cd frontend
npm install
npm run dev
```

Open http://localhost:5173. The dev server proxies `/api` to the Flask backend on port 5000.

---

## Running the engine

The Cricsheet data and trained model files are **not** stored in this repository (they are large, and saved models depend on the scikit-learn version). Recreate them as below. Run all commands from `backend/` using the virtual environment's Python.

### 1. Get the data

Download the IPL ball-by-ball JSON files from [cricsheet.org/downloads](https://cricsheet.org/downloads/) (the IPL JSON zip) and unzip them into:

```
backend/data/cricsheet/
```

Check Cricsheet's licence terms before any commercial use.

### 2. Load matches into the database

```bash
python -m engine.ingest --limit 0
# optional: only certain seasons
python -m engine.ingest --limit 0 --seasons 2021,2022,2023,2024,2025,2026
```

The ingest prints a validation summary (duplicates, missing fields, quota problems). Super overs are excluded.

### 3. Train the models

```bash
python -m engine.outcome_model     # ball-outcome model
python -m engine.winprob           # win-probability model + calibration chart
```

Both train on earlier seasons and test on held-out seasons (default test seasons: 2025 and 2026). Splits are always by season, never by ball. Artifacts are saved to `backend/engine/artifacts/` and the calibration chart to `backend/engine/reports/`.

### 4. Run the tests

```bash
python -m pytest -q
```

Expected: all tests pass (20 at the time of writing).

---

## Project status

| Phase | Description | Status |
|---|---|---|
| Dashboard | React UI + Flask API + exports | Done (runs on demo data) |
| 1 | Data pipeline and match-state reconstruction | Done, tested |
| 2 | Ball-outcome model | Done, tested |
| 3 | Monte Carlo simulator | Done, tested |
| 4 | Win-probability model | Built; **calibration needs work**, no tests yet |
| 5 | Decision Score engine | Not started |
| 6 | Plan capture, ball tagging, decision-recording API | Not started |
| 7 | Backtesting, methodology page, auth and migrations | Not started |

### Known issues

- **Win probability is not well calibrated** on held-out 2025 and 2026 chases. It underestimates chasing teams, with the largest bin gap about 23 percentage points against a target of 5. Likely causes (unconfirmed) are rising scoring in recent seasons, or a labelling or feature issue.
- **The dashboard shows demo data.** Scores, alternatives and delivery details in `seed.py` are hand-written, not computed. Matches are marked `source = "seed"`, and engine-loaded matches `source = "engine"`.
- **Demo content names real people** (coaches and analysts) with invented summaries. Treat it as placeholder text and do not present it as real.
- **Execution quality cannot come from Cricsheet.** The data has no line, length or pace, so execution needs manual tagging (planned for Phase 6).
- **Roles are a demo.** The role switcher sends a client-set `X-User-Role` header. It is not real authentication.
- **Saved model files are tied to a scikit-learn version.** If loading a model fails, retrain it with the commands above.

---

## Roadmap

1. Fix win-probability calibration and add its tests.
2. Build the Decision Score engine: decision score, luck percentile and confidence, computed from simulation.
3. Connect the engine to the dashboard in place of demo data.
4. Add plan capture and ball tagging to enable the execution score.
5. Backtest on thousands of historical overs, publish the methodology, and add real authentication and migrations.

---

## Design principles

- **Judge the decision, not the result.** Only information available before the decision is used.
- **No leakage.** Train and test splits are by match or season, never by ball.
- **Honest uncertainty.** Close options should be reported as "reasonable", not "mistake". Outputs are "decision quality given the model", not truth.
- **The coach decides.** The score supports the coaching panel. It does not replace it.

---

## Data and licence

Ball-by-ball data comes from [Cricsheet](https://cricsheet.org). Review their terms before any commercial use. No project licence has been chosen yet. Add a `LICENSE` file before sharing the code more widely.