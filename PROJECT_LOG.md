# Project log

Concise record of decisions, commands, test outcomes and blockers.

## 2026-12-14 — Step 0: scaffold

**Source verification (before any code)**
- BrazilianFootball/Data: MIT license (© 2023 Igor Patrício Michels), Zenodo DOI 10.5281/zenodo.15207727.
- `results/processed/Serie_A_{year}_games.json` exists for 2013–2026.
- Format: dict keyed by match ID (`"001"`…`"380"`); same 13 fields in 2013, 2016, 2025, 2026.
- Observed quirks to handle: lowercase `x` in a score (2013, match `098`); 2016 has 379 matches
  (one team with 18 home matches; reason not established by this project); dates as `DD/MM/YYYY` strings.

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
  **2016 from data:** one fixture is absent: Chapecoense (home) vs Atlético Mineiro
  (Chapecoense 18 home, Atlético Mineiro 18 away). The data identify the fixture but not why it
  is missing; the reason has not been established by this project.
  *Correction (2026-12-15): earlier versions of this entry and of the README attributed the
  absence to the Chapecoense air disaster. That was not verified and has been removed.*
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
- Run locally: 14 seasons downloaded (2025 skipped, identical), `clean.py` → 5,319 rows,
  only 2016 flagged. Committed code and `data/processed/matches.csv` separately.

## 2026-12-14 — Step 5: metrics (`src/metrics.py`)

- Indicators defined before computing (docstring of `metrics.py`): outcome rates; home/away
  points per match; **points advantage** (primary) with 95% CI (normal approximation, matches
  treated as independent — a limitation); home points share (0.5 = none; also depends on draw
  rate); goal advantage.
- `summary_table(df, by=...)` groups by any column, so later period comparisons
  (e.g. matches without crowds) reuse the same definitions.
- Home points share is commonly attributed to Pollard (1986); **reference verified later; see Step 7 references**.
- 7 tests with hand-checkable data (`tests/test_metrics.py`) → 28 passed in total.
- Sanity check: 2025 home-win rate 0.503 = 191/380, matching the earlier manual count.
- Run locally; `season_metrics.csv` committed.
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

## 2026-12-14 — GitHub (private)

- Commit author email switched to the GitHub noreply address (repo-local config) before any push;
  10 commits rewritten with `git rebase -r --root --exec "git commit --amend --no-edit --reset-author"`.
  Backup bundle taken first (`brasileirao-backup-2026-12-14.bundle`, stored outside the repo);
  `git diff 92f12b8 HEAD` empty (content unchanged).
- Private repo created: github.com/mrfiliperoberto/brasileirao-home-advantage. Verified: 10 commits,
  all noreply; local HEAD = origin/main; `data/raw/` not on the remote.
- Kept private until the README and notebook were complete.

## 2026-12-14 — Step 7: crowd-policy periods (`src/periods.py`, `src/compare_periods.py`)

**Evidence for the period dates** (publication dates; read in full except E8)
- E1 Agência Brasil, 2020-09-26: CBF and clubs keep the ban on fans.
  https://agenciabrasil.ebc.com.br/esportes/noticia/2020-09/cbf-e-clubes-mantem-proibicao-de-torcedores-em-jogos-do-brasileirao
- E2 Estado de Minas (column), 2021-02-25: 2020 season with empty stands since 2020-08-08.
  https://www.em.com.br/app/colunistas/kelen-cristina/2021/02/25/interna_kelen_cristina,1241097/a-principal-lembranca-que-o-brasileiro-de-2020-vai-deixar.shtml
- E3 Agência Brasil, 2021-09-08: Brasileirão council rejects the return of fans (equal-conditions rule).
  https://agenciabrasil.ebc.com.br/esportes/noticia/2021-09/conselho-do-brasileirao-rejeita-retorno-de-publico-estadios
- E4 Agência Brasil, 2021-09-16: STJD revokes the injunction allowing fans at Flamengo matches.
  https://agenciabrasil.ebc.com.br/esportes/noticia/2021-09/stjd-cassa-liminar-e-impede-presenca-da-torcida-em-jogos-do-flamengo
- E5 Agência Brasil, 2021-09-24: São Paulo state allows fans from October (30%, then 50%).
  https://agenciabrasil.ebc.com.br/esportes/noticia/2021-09/sao-paulo-autoriza-volta-do-publico-aos-estadios-partir-de-outubro
- E6 Agência Brasil, 2021-09-28: fans return from round 23, subject to local health authorities.
  https://agenciabrasil.ebc.com.br/esportes/noticia/2021-09/serie-conselho-tecnico-define-volta-do-publico-neste-fim-de-semana
- E7 Agência Brasil, 2021-10-19: CBF allows visiting fans.
  https://agenciabrasil.ebc.com.br/esportes/noticia/2021-10/cbf-libera-presenca-da-torcida-visitante-em-jogos
- E8 CBF official Série A 2021 table (seen only via a search summary, not read in full).
  https://www.cbf.com.br/futebol-brasileiro/tabelas/campeonato-brasileiro/serie-a/2021?documento=Tabela+Detalhada
- Cross-check with the data: round 22 ended 2021-09-26, round 23 started 2021-10-02; Flamengo's
  2021 home matches before round 23 fall before that date. The source has no attendance field.

**Period definitions** (derived at analysis time by `add_period`; `matches.csv` unchanged)
- `closed_doors`: season 2020 (by season, since it ran into Feb 2021) + season-2021 matches
  before `RETURN_DATE` = 2021-10-02 (first date of round 23).
- `partial_return`: season-2021 matches on or after 2021-10-02.
- `regular_periods`: seasons 2013–2019 and 2022–2026.
- Names: `regular_periods`, not `crowds`, because attendance at each match is not observed;
  `partial_return` because the actual return varied by municipality and stadium (E5, E6).
- Verified counts: closed_doors 594 (380 + 214), partial_return 166, regular_periods 4,559;
  total 5,319. `validate_period_counts` **stops** with `PeriodCountError` on any mismatch.

**Pre-specified comparisons** (defined before any group result was computed; descriptive only)
- A, main comparison: closed_doors (594) vs regular_periods (4,559).
- B, descriptive control for the time trend: closed_doors (594) vs seasons 2019 + 2022 (760).
- C, sensitivity analysis: season 2020 (380) vs every match outside closed_doors, i.e.
  regular_periods + partial_return (4,725). The 214 closed_doors matches of 2021 are in
  neither group. The first wording ("all other matches") contradicted the approved n=4,725
  (literally all others = 4,939); the size check caught it. The comparison group was defined as 4,725 matches outside the
  closed-doors period.
- Direction: difference = group_a − group_b. SE = sqrt(sd_a²/n_a + sd_b²/n_b), each group
  with its own SD; 95% CI = ±1.96·SE. Missing values are counted, not silently dropped.
- None of them shows causation: calendar, fixture congestion, travel, VAR and team strength
  also changed over these periods.

**Correction: precision vs power (design note)**
- An earlier draft called "±0.22 points per match" the smallest detectable difference. Wrong: that
  number is close to the **95% CI half-width** (1.96 × SE), i.e. precision.
- The approximate **minimum detectable effect** (80% power, two-sided α = 0.05) is
  (1.96 + 0.84) × SE, with SE = SD·sqrt(1/n1 + 1/n2) and SD = 2.466 (per-match point
  difference over all 5,319 matches — a planning value, not a per-group estimate).
  A: SE 0.108, half-width 0.21, MDE 0.30. B: SE 0.135, 0.26, 0.38. C: SE 0.132, 0.26, 0.37.
- Assumptions: (1) independent matches, (2) equal SD in both groups, (3) normal approximation.
- Limitation: matches are not independent (same teams play many times; team strength
  repeats), so true SEs are probably larger: CIs too narrow and MDEs optimistic.
- Decision: no MDE or power statement in the README; report estimates with CIs and the
  independence caveat only.

**References**
- Verified (Crossref): Pollard, R. (1986). Home advantage in soccer: a retrospective analysis.
  *Journal of Sports Sciences*, 4(3), 237–248. doi:10.1080/02640418608732122. To be cited
  **only as a classic reference on home advantage**; our points-advantage metric is not
  attributed to it.
- To read before citing any conclusion (full texts not read): Gómez, M. A. & Pollard, R.
  (2014), *Journal of Human Kinetics* 40, 5–6, doi:10.2478/hukin-2014-0001; McCarrick, D.,
  Bilalic, M., Neave, N. & Wolfson, S. (2021), *Psychology of Sport and Exercise* 56, 102013,
  doi:10.1016/j.psychsport.2021.102013.

**Results** (computed once, after the definitions above were fixed)
- A: closed_doors 0.444 vs regular_periods 0.736; difference −0.29 (95% CI −0.50 to −0.08).
- B: closed_doors 0.444 vs 2019 + 2022 0.588; difference −0.14 (95% CI −0.41 to +0.12).
- C: 2020 0.553 vs not_closed_doors 0.750; difference −0.20 (95% CI −0.46 to +0.06).
- Cross-checked with a plain pandas groupby (same means and n; 2020 and the 2019 + 2022
  weighted mean match `season_metrics.csv`). No missing values in any group.
- Reading: lower points advantage in the closed-doors period than in regular periods (A).
  Against adjacent seasons (B) and with 2020 alone (C) the observed gap is smaller and its
  CI includes zero, consistent with part of A reflecting the pre-existing decline (Step 5).
- Not pre-specified, so not interpreted: partial_return (n = 166) mean 1.14; within
  closed_doors, 2020 = 0.55 vs 2021-closed = 0.25.

**Figure and tests**
- `period_comparison.png`: one panel per comparison, both groups with 95% CI and n, the
  difference (upper − lower = group_a − group_b) with CI. Title chosen after seeing the
  results; it states only A, and the subtitle says the B and C CIs include zero.
- Tests: `tests/test_periods.py` (boundaries 2021-10-01/02, 2020 season in Feb 2021, 2019
  and 2022, out-of-scope seasons, missing 2021 date, count validation pass/fail, counts and
  comparison sizes on the committed data); 8 `compare_groups` tests in `test_metrics.py`
  (hand-checked values, direction, empty group, missing values, n used, CI unavailable);
  smoke test for the new figure → 59 passed.

## 2026-12-14 — Step 8: analysis notebook (`notebooks/analysis.ipynb`)

**Decisions**
- Sections: introduction, setup, dataset, data quality, exploration, metrics, spectator-
  restriction periods, comparisons A/B/C, statistical interpretation, limitations,
  conclusions, reproducibility. English, didactic, descriptive (no causal claims; no MDE).
- Reuses `src/` only (`load_matches`, `validate_season`, `add_match_columns`,
  `summary_table`, `add_period`, `validate_period_counts`, `EXPECTED_COUNTS`,
  `run_comparisons`, `Z_95`, `plots.plot_*`, `plots.FIGURES_DIR`). New code is limited to
  simple pandas exploration (counts, dates, crosstab) and checks.
- Project root: walk up from the notebook (`__vsc_ipynb_file__` in VS Code, otherwise the
  working directory) to the folder containing `src/config.py`, then assert it equals
  `config.PROJECT_ROOT`.
- Figures: drawn by the existing `plots.plot_*` functions into a temporary folder and
  shown with `IPython.display.Image`; `outputs/figures/` is never written, and the last
  cell checks this (SHA-256 of the committed PNGs at the start and end of the run). The
  `[saved] <path>` line is suppressed so no local path ends up in the outputs.
- Section 6.1 shows the points advantage of all three periods, including
  `partial_return` (n = 166, 1.14), labelled exploratory and descriptive, outside the
  pre-defined comparisons, without confidence intervals and without interpretation.
- Guards: the notebook stops if `season_metrics.csv` or `period_comparisons.csv` are not
  reproduced (tolerance 1e-4, the CSV rounding) or if any number quoted in the
  conclusions no longer matches the data (8 assertions).
- Committed with outputs. Executed with `--ExecutePreprocessor.record_timing=False` so
  that re-runs do not add timestamps.

**nbconvert**
- Compatibility checked before installing: `pip install --dry-run` resolved nbconvert
  7.18.0 (latest; requires Python ≥ 3.11) on 3.14.6; compiled dependencies (markupsafe,
  rpds-py, turbohtml) have cp314 Windows wheels. Pinned `nbconvert==7.18.0`; installed;
  `pip check` clean; kernel `python3` is the project venv's.

**Corrections after review** (before the final runs below)
- Cell 17: `point_diff` definition rewritten (+3 home win, 0 draw, −3 away win; the primary
  metric is its mean). The earlier text mixed points won with the point difference.
- Cell 37 (I1): shows `EXPECTED_COUNTS` next to the counts found; the import was unused.
- Cells 1, 2, 3, 55, 57 (I2): the closing message "outputs/figures/ was not modified" was
  printed, not checked. Now the SHA-256 of each committed PNG is recorded at the start and
  asserted equal at the end.
- Cell 3 (I3): `display.max_colwidth = None`; the 2016 validation messages and a stadium
  name were truncated.
- Cell 29 (I4): Figure 1 caption says the shaded band is the 2020 season only, while
  `closed_doors` also includes 214 matches of 2021.
- Cell 19 (R1): removed the repeated definition of `point_diff`; kept the explanation of
  the large SD and wide intervals.
- Cells 31, 33, 35 (R4): text under the figures no longer repeats the figure titles; it
  gives values from the tables instead (home-win share 44%–53%; home − away goals gap
  0.33 in 2021 to 0.59 in 2018), checked against `season_metrics.csv`.
- Kept on purpose: the independence assumption in Sections 8 and 9 (R2), the reading of
  A/B/C in Sections 8 and 10 (R3), the README sentence on `outputs/figures/` (D4).
- Documentation: README step 7 shows the command (D5); local paths removed from this log
  (D3).
- Scope check against the pre-review notebook: source changed only in cells 1, 2, 3, 17,
  19, 29, 31, 33, 35, 37, 55, 57; outputs changed only in cells 6 and 13 (full text), 37
  (expected column) and 57 (hash check); no cell ids changed; embedded figures identical.
  No change to methodology, data, results, `src/` or `tests/`.

**Checks run on the final version** (real executions)
- Run 1 (project root, relative path): exit 0; 29 code cells executed in order; 0 errors,
  0 stderr outputs, 4 figures; both CSVs reproduced; 8/8 conclusion checks true; figure
  hash check passed (4 PNGs).
- Run 2 (working directory outside the project, absolute path): exit 0; same results;
  byte-identical to run 1 (same SHA-256; `fc /b`: no differences).
- `pytest` → 59 passed.
- Privacy audit (every string in metadata, sources and outputs; images searched raw): no
  local paths, user names or e-mail. 3 pattern hits, all harmless: the word `.venv` in the
  instructions, the temporary-folder prefix, `s://` in a DOI URL. Metadata holds only the
  kernel name and the Python version.
- `git diff` empty for `data/`, `outputs/`, `src/`, `tests/`.
- Earlier, on the pre-review version only: a fresh virtual environment installed from
  `requirements.txt` executed the notebook identically. Not repeated on the final version;
  `requirements.txt` has not changed since.

**Simulation (not a real run)**
- nbconvert always starts the kernel in the notebook's folder, so VS Code starting from
  another folder was simulated: the setup cell was run with a working directory outside
  the project. With `__vsc_ipynb_file__` set → root found; without it → clear
  `FileNotFoundError`. Repeated on the final version.

**Limitations**
- The VS Code case is simulated, not tested inside VS Code.
- Saving the notebook from VS Code can change its metadata and execution counts; the
  committed version should be produced with the nbconvert command.
- File size about 547 KB, mostly the 4 embedded figures.
- The figure hash check shows that a run did not change `outputs/figures/`; comparison
  with the committed versions is done by `git status`.
- Console warnings during execution (pyzmq Proactor event loop; kernel over local TCP
  without encryption) go to the terminal, not into the notebook; harmless for local use.

## Step 9: public-release audit (2026-12-15)

- Publication audit carried out on 2026-12-15, before making the repository public.
- Inspected: the full Git history (all commits, branches, tags and every historical file
  version), the tracked and ignored files, the notebook structure (metadata, execution
  counts, outputs, embedded figures) and common secret and personal-data patterns.
- No confirmed secrets and no personal e-mail addresses found in the repository history;
  all commits use the GitHub noreply address.
- `python -m pytest -q` → 59 passed.
- **Not repeated during this audit** (previously reported checks only): notebook execution,
  the byte-identical execution check, the clean-clone CSV reproduction and the eight
  conclusion assertions.
- Corrected: the unsupported explanation for the missing 2016 fixture (Step 2 entry, with a
  correction note); personal and internal references in this log; the README wording of the
  research question ("the period of COVID-19 spectator restrictions").
- No changes to the data, analysis code, tests, notebook or Git history.
