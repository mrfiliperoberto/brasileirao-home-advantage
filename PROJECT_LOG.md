# Project log

Concise record of decisions, commands, test outcomes and blockers.

## 2026-12-14 — Step 0: scaffold

**Source verification (before any code)**
- BrazilianFootball/Data: MIT license (© 2023 Igor Patrício Michels), Zenodo DOI 10.5281/zenodo.15207727.
- `results/processed/Serie_A_{year}_games.json` exists for 2013–2026.
- Format: dict keyed by match ID (`"001"`…`"380"`); same 13 fields in 2013, 2016, 2025, 2026.
- Observed quirks to handle: lowercase `x` in a score (2013, match `098`); 2016 has 379 matches
  (one team with 18 home matches; cause still to be confirmed from the data); dates as `DD/MM/YYYY` strings.

**Environment**
- `python` on PATH is the Windows Store alias; use `py -3.14` (3.14.6) to create the venv.

**Decisions**
- Raw JSON is not committed (re-downloadable, ~23 MB); the cleaned match table will be.
- Folders (`data/`, `src/`, `tests/`, …) are created when their first real file is written,
  not as empty placeholders.
- `requirements.txt` pins the 5 direct dependencies to the versions installed with Python 3.14.6
  (requests 2.34.2, pandas 3.1.2, matplotlib 3.11.2, pytest 9.2.0, ipykernel 7.4.0);
  transitive dependencies are left to pip. Note: pandas 3.x, so some pandas 2 tutorials may differ.
- Season range: **2013–2026** (decided 2026-12-14). 2026 is complete in the source (380 matches);
  note in limitations that it started in January (World Cup year calendar).

## 2026-12-14 — Step 1: collection (`src/collect.py`)

- Downloads `Serie_A_{season}_games.json` from the source's `main` branch to `data/raw/`, byte-for-byte.
- Skips existing files unless `--overwrite`; `raise_for_status()` on HTTP errors; 30 s timeout;
  checks the body parses as a JSON object; writes to `.part` then renames (no truncated files).
- Pre-check in a temporary folder: fresh download (380 records, 1,768 KB), skip, overwrite,
  and season 1999 → HTTP 404 with no file left behind.
- To do (Step 4): pin `SOURCE_REF` to a source commit SHA and record the retrieval date.

## 2026-12-14 — Step 2: parsing and validation (`src/clean.py`)

- One row per match: season, match_id, date, stadium, home/away team, goals, outcome (H/D/A), points (3-1-0).
- Score regex `^\s*(\d+)\s*[xX]\s*(\d+)\s*$`; invalid scores raise `ValueError` with the match ID.
- Dates parsed with explicit `%d/%m/%Y`. Team names kept as in the source (no normalisation needed
  for season-level metrics).
- `validate_season` reports (does not fix): match count, duplicate IDs, repeated fixtures, self-play,
  team count, 19 home/19 away per team, dates outside season/season+1.
- Pre-check on 2013, 2016, 2025, 2026: no problems in 2013/2025/2026; 2013 match 098 (`1 x 2`) parsed.
  **2016 confirmed from data:** the missing match is Chapecoense (home) vs Atlético Mineiro
  (Chapecoense 18 home, Atlético 18 away) — the fixture not played after the Chapecoense air disaster.
- Run on 2025: 380 matches, all checks passed; `data/processed/matches.csv` written.
- Bug found while exploring: `pd.read_csv` turned match_id `"001"` into `1` (CSV stores no types).
  Added `load_matches()` that reads with `dtype={"match_id": str}`; use it everywhere downstream.
- `matches.csv` is not committed yet (2025 only); it will be committed after Step 4 (all seasons).
- Observed (Step 2): stadium city spelling varies ("Sao Paulo" vs "São Paulo"); irrelevant unless stadiums are analysed.

## 2026-12-14 — Step 3: tests (`tests/test_clean.py`)

- `pyproject.toml` holds only pytest config (`pythonpath = ["src"]`, `testpaths = ["tests"]`).
- 21 tests (parametrized): valid/invalid scores, H/D/A, 3-1-0 points, one row per match,
  day-first dates, error names the bad match, validation passes a complete synthetic
  season and detects a missing fixture (2016-like). Synthetic 3-team league, no network.
- `collect.py` not unit-tested (would need HTTP mocking); its manual checks are logged in Step 1.
- Result: `python -m pytest -v` → 21 passed.
- Deliberate failure exercise: changing the date format to `%m/%d/%Y` made
  `test_dates_are_read_day_first` fail (`(6, 1) == (1, 6)`) while the code ran without errors;
  reverted with `git restore src/clean.py` → 21 passed.

## 2026-12-14 — Step 4: all seasons (2013–2026)

- New `src/config.py`: single source of truth for paths, `SEASONS` (2013–2026) and the pinned
  source commit `763aa75b1da7237d5185d2103845abb0fbc291e6` (2026-12-09). `collect.py` and
  `clean.py` import from it and default to the full period (`--seasons` still available).
- `collect.py` continues past a failed season, prints a summary and exits 1 if any failed.
- Pre-check (temporary folder): 14 seasons downloaded from the pinned commit; 5,319 matches;
  all validation checks pass except 2016 (379 matches; Chapecoense 18 home, Atlético Mineiro 18 away).
  2025 file identical (SHA-256) to the one downloaded earlier from `main`.
- Season date spans worth noting: 2020 ran 2020-08-08 to 2021-02-25 (COVID, mostly without crowds);
  2022 ended 2022-11-13 (Qatar World Cup); 2026 ran 2026-01-28 to 2026-12-02.
- Ran on Filipe's machine: 14 seasons downloaded (2025 skipped, identical), `clean.py` → 5,319 rows,
  only 2016 flagged. Committed code and `data/processed/matches.csv` separately.

## 2026-12-14 — Step 5: metrics (`src/metrics.py`)

- Indicators defined before computing (docstring of `metrics.py`): outcome rates; home/away
  points per match; **points advantage** (primary) with 95% CI (normal approximation, matches
  treated as independent — a limitation); home points share (0.5 = none; also depends on draw
  rate); goal advantage.
- `summary_table(df, by=...)` groups by any column, so later period comparisons
  (e.g. matches without crowds) reuse the same definitions.
- Home points share is commonly attributed to Pollard (1986); **reference not yet verified** —
  check before citing.
- 7 tests with hand-checkable data (`tests/test_metrics.py`) → 28 passed in total.
- Sanity check: 2025 home-win rate 0.503 = 191/380, matching the earlier manual count.
- Ran on Filipe's machine; `season_metrics.csv` committed.
- First reading (descriptive, to be confirmed): points advantage > 0 and CI lower bound > 0 in all
  14 seasons; overall 0.72 (95% CI 0.65–0.78). Lowest 2017 (0.45), highest 2018 (1.06) —
  picked after seeing the data, so beware multiple comparisons. 2020 (0.55) was not the lowest;
  2013–2016 average ≈ 0.85 vs 2019–2024 ≈ 0.60, i.e. a decline that seems to predate COVID-19.
- Open task: crowd/no-crowd comparison by period needs a **verified source** for when fans
  returned to Série A stadiums in 2021; do not hardcode dates from memory.

## 2026-12-14 — Step 6: figures (`src/plots.py`)

- Three PNGs in `outputs/figures/`: points advantage with 95% CIs (COVID-19 season shaded,
  overall mean dashed), stacked outcome shares, home vs away goals per match.
- Colours: home `#257de0`, away `#f47230` (validated for colour-blind separation; orange is
  below 3:1 contrast on white, so identity is carried by legend/direct labels), draw neutral grey.
- Titles state findings; each was checked against `season_metrics.csv` (true in all 14 seasons).
- Rendered and inspected visually; fixed a clipped label and a below-zero axis on figure 1.
- `tests/test_plots.py`: smoke test (each figure function writes a PNG) → 29 passed in total.
