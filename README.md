# Brasileirão Home Advantage

> **Status: work in progress.** The project scaffold is in place; data collection
> and analysis have not been implemented yet. No findings are reported here until
> they have been computed and validated.

## Research question

Is home advantage observable in Brazilian football's top division (Campeonato
Brasileiro Série A), and how has it changed over time?

**Scope:** Série A seasons 2013–2026 (match-level results).

## Data source

Match data comes from the **BrazilianFootball/Data** repository by Igor Patrício
Michels, which scrapes the official CBF match reports (*súmulas*):

- Repository: <https://github.com/BrazilianFootball/Data>
- DOI: [10.5281/zenodo.15207727](https://doi.org/10.5281/zenodo.15207727)
- License: MIT, © 2023 Igor Patrício Michels

Raw files are not stored in this repository; they are downloaded by the
collection script from a **pinned source commit**
([`763aa75`](https://github.com/BrazilianFootball/Data/tree/763aa75b1da7237d5185d2103845abb0fbc291e6),
2026-12-09), so every run uses identical files. Data retrieved on 2026-12-14.

**Coverage:** 5,319 matches — 380 per season, except 2016 (379). The missing 2016
match is Chapecoense vs Atlético Mineiro (final round), not played after the
Chapecoense air disaster; this is confirmed by the per-team home/away counts.

## Setup

Requires Python 3.14 on Windows (the `py` launcher):

```powershell
py -3.14 -m venv .venv
.\.venv\Scripts\Activate.ps1
python -m pip install -r requirements.txt
```

## License

Code in this repository is released under the MIT License (see `LICENSE`).
Source data remains subject to the license of the original repository.
