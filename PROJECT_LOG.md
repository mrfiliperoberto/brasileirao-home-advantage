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
