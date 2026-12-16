# Brasileirão Home Advantage

How large is home advantage in Brazil's top football division, and was it different
under COVID-19 spectator restrictions? This project analyses 5,319
Série A matches (seasons 2013–2026) with a small, tested Python pipeline.

**Summary.** Home teams earned on average 0.72 more points per match than away teams
(95% CI 0.65–0.78). The advantage was positive in each of the 14 seasons. In the
closed-doors period (the 2020 season and 2021 until 1 October) it was 0.44 points per
match, against 0.74 in regular periods. Compared with the adjacent seasons 2019 and
2022 the gap was smaller, and its confidence interval included zero. All results are
descriptive; none of them shows what causes home advantage.

## Research question

Is home advantage observable in Campeonato Brasileiro Série A, and how has it changed
over time, including the period of COVID-19 spectator restrictions?

Home advantage in football has been studied for decades; see Pollard (1986) for a
classic analysis. The metrics used here are defined below and are this project's own
choices.

## Data

Match results come from the **BrazilianFootball/Data** repository by Igor Patrício
Michels, which scrapes the official CBF match reports (*súmulas*):

- Repository: <https://github.com/BrazilianFootball/Data>
- DOI: [10.5281/zenodo.15207727](https://doi.org/10.5281/zenodo.15207727)
- License: MIT, © 2023 Igor Patrício Michels

Raw files are not stored in this repository. The collection script downloads them from
a **pinned source commit**
([`763aa75`](https://github.com/BrazilianFootball/Data/tree/763aa75b1da7237d5185d2103845abb0fbc291e6),
2026-12-09), so every run uses identical files. **Data retrieved on 2026-12-14.**

**Coverage at retrieval:** 5,319 matches, 380 per season except 2016.

- **2016 (379 matches).** The source file has 379 matches instead of the 380 of a
  20-team double round-robin. The per-team counts identify the missing fixture as
  Chapecoense (home) vs Atlético Mineiro: Chapecoense has 18 home matches and
  Atlético Mineiro 18 away matches, against 19 for every other team. This project
  has not verified from an official document why the match is absent. The season
  is analysed with its 379 matches.
- **2026.** The source file had 380 matches (2026-01-28 to 2026-12-02) on 2026-12-14,
  and every team has 19 home and 19 away matches. The results describe the data
  available in the source on that date; this project has not independently
  confirmed that the season is final.
- **2020** was played from 2020-08-08 to 2021-02-25. Matches are assigned to the season
  given by the source, not to the calendar year.

The source has no attendance data.

## Method

**Points advantage (primary metric).** For each match, the home team's points minus
the away team's points (3 for a win, 1 for a draw, 0 for a loss), so each match
contributes +3, 0 or −3. The points advantage of a group of matches is the mean of
these values, which equals home points per match minus away points per match. Zero
means no home advantage.

**Secondary metrics:** shares of home wins, draws and away wins; home share of all
points awarded; goals per match by home and away teams. All metrics are computed per
season in `data/processed/season_metrics.csv`.

**Confidence intervals.** 95% CI = mean ± 1.96 × SD / √n, where SD is the sample
standard deviation of the per-match point difference and n the number of matches
(normal approximation). The overall value (0.72) is the mean over all 5,319 matches,
which is the same as the season values weighted by their number of matches; the
unweighted mean of the 14 season values is 0.716, practically the same.

**Periods.** Each match is assigned to a period, derived at analysis time
(`src/periods.py`); the match table itself is not changed.

| Period | Rule | Matches |
|---|---|---:|
| `closed_doors` | 2020 season, plus 2021 matches before 2 October 2021 | 594 |
| `partial_return` | 2021 matches from 2 October 2021 | 166 |
| `regular_periods` | seasons 2013–2019 and 2022–2026 | 4,559 |

Fans were allowed back from round 23 of 2021 (first match on 2 October), with the
actual return decided by local health authorities. The dates come from news reports
(mainly Agência Brasil) and were cross-checked against the match dates; sources with
URLs are listed in `src/periods.py`. The names are deliberately cautious:
`closed_doors` is an operational classification based on the official restrictions on
spectators, not proof that no authorised person was in the stands at any of these
matches; `regular_periods` means that no pandemic-wide ban on fans was in force, not that fans
attended every match, and `partial_return` reflects that the return varied by city and
stadium. The analysis stops if these counts change.

**Comparisons.** Three comparisons were defined before any group result was computed:

- **A — main comparison:** `closed_doors` vs `regular_periods`.
- **B — descriptive control for the time trend:** `closed_doors` vs the adjacent
  seasons 2019 and 2022 (760 matches).
- **C — sensitivity analysis:** the 2020 season alone (380 matches) vs all matches
  outside `closed_doors`, i.e. `regular_periods` plus `partial_return` (4,725
  matches). The 214 closed-doors matches of 2021 belong to neither group.

Difference = first group − second group. Its standard error is
√(SD₁²/n₁ + SD₂²/n₂), with each group's own SD, and the 95% CI is ± 1.96 × SE.

## Results

### Figure 1 — Points advantage by season

![Points advantage per season with 95% confidence intervals](outputs/figures/points_advantage.png)

*Points advantage (home − away points per match) for each season, 2013–2026, with 95%
confidence intervals. Shaded: the 2020 season. Dashed line: 2013–2026 overall value.*

The advantage was positive in every season, and every season's interval excludes zero.
Season values range from 0.45 (2017) to 1.06 (2018); with 14 seasons and wide
intervals, single-season highs and lows should not be over-interpreted.

### Figure 2 — Match outcomes by season

![Share of home wins, draws and away wins per season](outputs/figures/outcome_shares.png)

*Share of matches ending in a home win, draw or away win, per season, 2013–2026.*

Home wins were the most frequent outcome in every season (44%–53% of matches). Over
the whole period: 48.5% home wins, 26.8% draws, 24.7% away wins.

### Figure 3 — Goals per match

![Home and away goals per match per season](outputs/figures/goals_per_match.png)

*Average goals per match scored by the home and by the away team, per season,
2013–2026.*

Home teams scored more goals per match than away teams in every season (1.43 vs 0.97
over the whole period).

### Figure 4 — Comparisons between periods

![Points advantage by period with 95% confidence intervals](outputs/figures/period_comparison.png)

*Points advantage with 95% CIs for the two groups of each pre-defined comparison
(A, B, C), with group sizes and the difference between groups. Groups are defined in
the Method section; they cover different seasons and are not equivalent in
composition.*

| Comparison | First group | Second group | Difference (95% CI) |
|---|---|---|---|
| A — main | closed_doors: 0.44 (n = 594) | regular_periods: 0.74 (n = 4,559) | −0.29 (−0.50 to −0.08) |
| B — time trend | closed_doors: 0.44 (n = 594) | 2019 + 2022: 0.59 (n = 760) | −0.14 (−0.41 to +0.12) |
| C — sensitivity | 2020 season: 0.55 (n = 380) | outside closed_doors: 0.75 (n = 4,725) | −0.20 (−0.46 to +0.06) |

The points advantage was lower in the closed-doors period than in regular periods (A).
Within the closed-doors group itself the estimate stayed positive (0.44; 95% CI
0.25–0.64): home teams still earned more points per match than away teams in those
matches. This describes the observed matches only; it says nothing about how much
of home advantage is due to fans. Against the adjacent seasons (B)
and with the 2020 season alone (C) the observed gaps point the same way but are
smaller, and their intervals include zero. Part of the difference in A may therefore
reflect changes over time rather than the absence of fans alone.

Full values: `data/processed/season_metrics.csv` and
`data/processed/period_comparisons.csv`.

## Limitations

- **Matches are not independent.** The same teams play many times, so team strength
  repeats across matches. The intervals treat matches as independent and are probably
  too narrow.
- **No attendance data.** Periods describe rules on fans, not the number of fans at
  each match.
- **Other things changed at the same time** as the ban on fans: calendar and fixture
  congestion, travel, refereeing and VAR, squads. None of the comparisons isolates the
  effect of fans, and none is causal.
- **Many seasons, many intervals.** Season highs and lows were noticed after seeing the
  data; some variation between 14 seasons is expected by chance.
- **Coverage notes:** 2016 has 379 matches; 2026 reflects the source on 2026-12-14
  (see Data).

## Reproduce

Tested on Windows 11 with Python 3.14.6. The commands below use PowerShell and the
`py` launcher. On macOS or Linux, the equivalent commands (`python3.14 -m venv .venv`,
`source .venv/bin/activate`) should work but have not been tested.

```powershell
git clone https://github.com/mrfiliperoberto/brasileirao-home-advantage.git
cd brasileirao-home-advantage
py -3.14 -m venv .venv
.\.venv\Scripts\Activate.ps1
python -m pip install -r requirements.txt
```

Run the pipeline in this order (step 1 needs internet access, about 23 MB):

| Step | Command | Output |
|---|---|---|
| 1 | `python src/collect.py` | 14 season files in `data/raw/` (not committed) |
| 2 | `python src/clean.py` | `data/processed/matches.csv` (5,319 rows); 2016 is reported with 379 matches |
| 3 | `python src/metrics.py` | `data/processed/season_metrics.csv` (14 rows) |
| 4 | `python src/compare_periods.py` | `data/processed/period_comparisons.csv` (3 rows) |
| 5 | `python src/plots.py` | 4 figures in `outputs/figures/` |
| 6 | `python -m pytest` | 59 tests pass |
| 7 | `jupyter nbconvert --execute …` (full command below) | `notebooks/analysis.ipynb` executed, with all outputs |

Steps 2–5 overwrite the committed files with identical content: on 2026-12-14 the full
pipeline was run from a fresh clone and `git status` showed no changes. The tests use
only the committed files and synthetic data, so step 6 also works without steps 1–5.

**Notebook.** `notebooks/analysis.ipynb` walks through the analysis step by step, reusing
the functions in `src/`, and checks that it reproduces the committed CSVs. It is committed
with its outputs, so it can be read on GitHub without running it. It needs only the
committed files in `data/processed/`. To re-run it from the project root:

```powershell
jupyter nbconvert --to notebook --execute --inplace --ExecutePreprocessor.record_timing=False notebooks/analysis.ipynb
```

or open it in VS Code, select the `.venv` kernel and run all cells. The notebook draws its
figures in a temporary folder, so `outputs/figures/` is not modified.

Dependencies (pinned in `requirements.txt`): requests, pandas, matplotlib, pytest,
ipykernel, nbconvert.

## Project structure

```
src/
  config.py           paths, seasons, pinned source commit
  collect.py          download raw season files
  clean.py            parse and validate matches -> matches.csv
  metrics.py          home-advantage metrics and group comparisons
  periods.py          crowd-policy periods (rules and sources)
  compare_periods.py  comparisons A, B, C -> period_comparisons.csv
  plots.py            figures
tests/                unit and data tests (pytest)
notebooks/
  analysis.ipynb      step-by-step analysis, committed with outputs
data/processed/       derived tables (committed)
outputs/figures/      figures (committed)
PROJECT_LOG.md        decisions, checks and corrections
```

## References

- Pollard, R. (1986). Home advantage in soccer: a retrospective analysis. *Journal of
  Sports Sciences*, 4(3), 237–248. <https://doi.org/10.1080/02640418608732122>
- Michels, I. P. BrazilianFootball/Data [dataset]. Zenodo.
  <https://doi.org/10.5281/zenodo.15207727>

**Further reading (not yet reviewed)**

- Gómez, M.-Á., & Pollard, R. (2014). Calculating the home advantage in soccer leagues.
  *Journal of Human Kinetics*, 40, 5–6. <https://doi.org/10.2478/hukin-2014-0001>
- McCarrick, D., Bilalić, M., Neave, N., & Wolfson, S. (2021). Home advantage during the
  COVID-19 pandemic: Analyses of European football leagues. *Psychology of Sport and
  Exercise*, 56, 102013. <https://doi.org/10.1016/j.psychsport.2021.102013>

## How this project was built

This is an independent learning project, developed with AI assistance.

- **My role:** I defined the research question, scope and data source;
  wrote the instructions for each step; reviewed the code and outputs;
  ran the pipeline and tests; and inspected the figures. I am still
  developing my Python skills.
- **AI assistance:** Claude Code (Anthropic), used in VS Code, wrote most
  of the code, the tests and first drafts of the documentation under my
  instructions.
- **Responsibility:** the interpretations and any errors are mine. AI
  tools are not authors of this work.

## License

Code in this repository is released under the MIT License (see `LICENSE`).
Source data remains subject to the license of the original repository.
