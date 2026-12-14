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
collection script.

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
