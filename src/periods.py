"""Classify each match into a crowd-policy period (derived variable, never stored).

Periods
-------
- closed_doors:    all of season 2020, plus season-2021 matches dated before RETURN_DATE.
- partial_return:  season-2021 matches dated on or after RETURN_DATE.
- regular_periods: seasons 2013-2019 and 2022-2026.

Season 2020 is classified by season, not by date: it was played from 2020-08-08 to
2021-02-25, so some of its matches have 2021 dates and must still be closed_doors.

Why "regular_periods" and not "crowds": the source has no attendance data, so we cannot
show that fans were present at each match. The label only says that no pandemic-wide
ban on fans was in force. Likewise "partial_return" means the ban had been lifted at
Série A level; capacity limits and the actual return depended on local health
authorities, municipality and stadium (E5, E6), so it is not "matches with crowds".

RETURN_DATE (2021-10-02) is the first date of round 23 in the data, the round from which
the Série A technical council allowed fans back (E6). Round 22 ended on 2021-09-26.
Earlier injunction-based attendance (Flamengo) was revoked by the STJD (E4), and
Flamengo's 2021 Série A home matches before round 23 were checked to fall before
RETURN_DATE.

Evidence (accessed 2026-12-14; dates are publication dates)
-----------------------------------------------------------
E1  Agência Brasil, 2020-09-26 - CBF and clubs keep the ban on fans in the Brasileirão.
    https://agenciabrasil.ebc.com.br/esportes/noticia/2020-09/cbf-e-clubes-mantem-proibicao-de-torcedores-em-jogos-do-brasileirao
E2  Estado de Minas (column), 2021-02-25 - 2020 season played with empty stands since 2020-08-08.
    https://www.em.com.br/app/colunistas/kelen-cristina/2021/02/25/interna_kelen_cristina,1241097/a-principal-lembranca-que-o-brasileiro-de-2020-vai-deixar.shtml
E3  Agência Brasil, 2021-09-08 - Brasileirão council rejects the return of fans (equal-conditions rule).
    https://agenciabrasil.ebc.com.br/esportes/noticia/2021-09/conselho-do-brasileirao-rejeita-retorno-de-publico-estadios
E4  Agência Brasil, 2021-09-16 - STJD revokes the injunction allowing fans at Flamengo matches.
    https://agenciabrasil.ebc.com.br/esportes/noticia/2021-09/stjd-cassa-liminar-e-impede-presenca-da-torcida-em-jogos-do-flamengo
E5  Agência Brasil, 2021-09-24 - São Paulo state allows fans from October (30%, then 50%; vaccination required).
    https://agenciabrasil.ebc.com.br/esportes/noticia/2021-09/sao-paulo-autoriza-volta-do-publico-aos-estadios-partir-de-outubro
E6  Agência Brasil, 2021-09-28 - Série A technical council: fans return from round 23, subject to local authorities.
    https://agenciabrasil.ebc.com.br/esportes/noticia/2021-09/serie-conselho-tecnico-define-volta-do-publico-neste-fim-de-semana
E7  Agência Brasil, 2021-10-19 - CBF allows visiting fans.
    https://agenciabrasil.ebc.com.br/esportes/noticia/2021-10/cbf-libera-presenca-da-torcida-visitante-em-jogos
E8  CBF, official Série A 2021 table (round dates; seen only via a search summary, not read in full).
    https://www.cbf.com.br/futebol-brasileiro/tabelas/campeonato-brasileiro/serie-a/2021?documento=Tabela+Detalhada
"""

import pandas as pd

from config import SEASONS

CLOSED_DOORS = "closed_doors"
PARTIAL_RETURN = "partial_return"
REGULAR_PERIODS = "regular_periods"
PERIODS = [REGULAR_PERIODS, CLOSED_DOORS, PARTIAL_RETURN]

RETURN_DATE = pd.Timestamp("2021-10-02")  # first match date of round 23 (E6)

# Verified against data/processed/matches.csv (2026-12-14); total 5,319.
EXPECTED_COUNTS = {
    "closed_doors": 594,      # 2020 (380) + 2021 before RETURN_DATE (214)
    "partial_return": 166,    # 2021 on or after RETURN_DATE
    "regular_periods": 4559,  # 2013-2019 and 2022-2026 (2016 has 379)
}


class PeriodCountError(ValueError):
    """Raised when the period counts differ from EXPECTED_COUNTS."""


def classify_period(season: int, date) -> str:
    """Return the crowd-policy period of one match.

    Raises ValueError for a season outside the project scope, or for a missing/invalid
    date in season 2021 (the only season where the date decides the period).
    """
    if season not in SEASONS:
        raise ValueError(
            f"Season {season} is outside the project scope ({SEASONS[0]}-{SEASONS[-1]})."
        )
    if season == 2020:
        return CLOSED_DOORS
    if season == 2021:
        timestamp = pd.Timestamp(date)  # raises on text that is not a date
        if pd.isna(timestamp):
            raise ValueError("Season 2021 match without a date: cannot classify it.")
        return CLOSED_DOORS if timestamp < RETURN_DATE else PARTIAL_RETURN
    return REGULAR_PERIODS


def add_period(matches: pd.DataFrame) -> pd.DataFrame:
    """Return a copy with a derived `period` column; the input is not modified."""
    periods = [classify_period(season, date)
               for season, date in zip(matches["season"], matches["date"])]
    return matches.assign(period=periods)


def period_counts(matches: pd.DataFrame) -> dict[str, int]:
    """Number of matches per period (0 for a period with no matches)."""
    counts = matches["period"].value_counts()
    return {period: int(counts.get(period, 0)) for period in EXPECTED_COUNTS}


def validate_period_counts(matches: pd.DataFrame,
                           expected: dict[str, int] = EXPECTED_COUNTS) -> dict[str, int]:
    """Stop with PeriodCountError unless every period count equals `expected`."""
    found = period_counts(matches)
    unknown = sorted(set(matches["period"]) - set(expected))
    if found != expected or unknown:
        lines = [f"  {period}: expected {expected[period]}, found {found[period]}"
                 for period in expected]
        if unknown:
            lines.append(f"  unexpected period labels: {unknown}")
        raise PeriodCountError("Period counts differ from the verified values:\n"
                               + "\n".join(lines))
    return found
