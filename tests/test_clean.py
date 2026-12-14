"""Unit tests for src/clean.py: score parsing, outcomes, points and validation."""

import pytest

from clean import (
    match_outcome,
    outcome_points,
    parse_score,
    season_to_dataframe,
    validate_season,
)


# --- parse_score -----------------------------------------------------------

@pytest.mark.parametrize(
    "text, expected",
    [
        ("1 X 0", (1, 0)),
        ("1 x 2", (1, 2)),    # lowercase x, as in Série A 2013 match 098
        (" 2X1 ", (2, 1)),    # missing inner spaces, extra outer spaces
        ("10 X 3", (10, 3)),  # two-digit score
    ],
)
def test_parse_score_valid(text, expected):
    assert parse_score(text) == expected


@pytest.mark.parametrize("text", ["1 X", "1 - 0", "1 X 1 (WO)", "", "a X b"])
def test_parse_score_rejects_invalid(text):
    with pytest.raises(ValueError):
        parse_score(text)


# --- match_outcome and outcome_points --------------------------------------

@pytest.mark.parametrize(
    "home, away, expected",
    [(2, 1, "H"), (1, 1, "D"), (0, 0, "D"), (0, 3, "A")],
)
def test_match_outcome(home, away, expected):
    assert match_outcome(home, away) == expected


@pytest.mark.parametrize(
    "outcome, expected",
    [("H", (3, 0)), ("D", (1, 1)), ("A", (0, 3))],
)
def test_outcome_points(outcome, expected):
    assert outcome_points(outcome) == expected


# --- season_to_dataframe and validate_season (synthetic data) ---------------

def make_raw_season() -> dict:
    """A tiny made-up league: 3 teams, double round robin = 6 matches."""
    fixtures = [
        ("01/06/2025", "Alpha / AA", "Beta / BB", "2 X 1"),
        ("02/06/2025", "Beta / BB", "Gamma / GG", "0 X 0"),
        ("03/06/2025", "Gamma / GG", "Alpha / AA", "1 x 3"),
        ("08/06/2025", "Beta / BB", "Alpha / AA", "1 X 1"),
        ("09/06/2025", "Gamma / GG", "Beta / BB", "2 X 0"),
        ("10/06/2025", "Alpha / AA", "Gamma / GG", "0 X 1"),
    ]
    return {
        f"{i:03d}": {"Date": date, "Stadium": "Test Stadium / Town",
                     "Home": home, "Away": away, "Result": result}
        for i, (date, home, away, result) in enumerate(fixtures, start=1)
    }


def test_season_to_dataframe_builds_one_row_per_match():
    df = season_to_dataframe(make_raw_season(), 2025)

    assert len(df) == 6
    assert df["match_id"].tolist()[:2] == ["001", "002"]
    first = df.iloc[0]
    assert (first["home_goals"], first["away_goals"], first["outcome"]) == (2, 1, "H")
    assert (first["home_points"], first["away_points"]) == (3, 0)


def test_dates_are_read_day_first():
    df = season_to_dataframe(make_raw_season(), 2025)
    first_date = df.loc[0, "date"]
    # "01/06/2025" must be 1 June, not 6 January.
    assert (first_date.day, first_date.month) == (1, 6)


def test_invalid_score_error_names_the_match():
    raw = make_raw_season()
    raw["004"]["Result"] = "W.O."
    with pytest.raises(ValueError, match="match 004"):
        season_to_dataframe(raw, 2025)


def test_validate_season_passes_complete_season():
    df = season_to_dataframe(make_raw_season(), 2025)
    assert validate_season(df, 2025, expected_matches=6, expected_teams=3) == []


def test_validate_season_detects_missing_match():
    raw = make_raw_season()
    del raw["006"]  # Alpha (home) vs Gamma never played, like 2016's missing fixture
    df = season_to_dataframe(raw, 2025)

    problems = validate_season(df, 2025, expected_matches=6, expected_teams=3)

    assert "5 matches (expected 6)" in problems
    assert any(p.startswith("Alpha / AA: 1 home") for p in problems)
    assert any(p.startswith("Gamma / GG: 2 home / 1 away") for p in problems)
