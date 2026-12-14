"""Unit tests for src/metrics.py, using small tables that can be checked by hand."""

import math

import pandas as pd
import pytest

from metrics import summary_table


def make_matches() -> pd.DataFrame:
    """2025: H 2-0, H 1-0, D 1-1, A 0-2.  2026: H 1-0, A 0-1 (perfectly balanced)."""
    rows = [
        # season, match_id, home_goals, away_goals, outcome, home_points, away_points
        (2025, "001", 2, 0, "H", 3, 0),
        (2025, "002", 1, 0, "H", 3, 0),
        (2025, "003", 1, 1, "D", 1, 1),
        (2025, "004", 0, 2, "A", 0, 3),
        (2026, "001", 1, 0, "H", 3, 0),
        (2026, "002", 0, 1, "A", 0, 3),
    ]
    columns = ["season", "match_id", "home_goals", "away_goals",
               "outcome", "home_points", "away_points"]
    return pd.DataFrame(rows, columns=columns)


def season_row(table: pd.DataFrame, season: int) -> pd.Series:
    return table.set_index("season").loc[season]


def test_one_row_per_season():
    table = summary_table(make_matches())
    assert table["season"].tolist() == [2025, 2026]
    assert table["matches"].tolist() == [4, 2]


def test_outcome_rates_2025():
    row = season_row(summary_table(make_matches()), 2025)
    assert row["home_win_rate"] == pytest.approx(0.50)
    assert row["draw_rate"] == pytest.approx(0.25)
    assert row["away_win_rate"] == pytest.approx(0.25)


def test_points_advantage_2025():
    # Home points 3+3+1+0 = 7 -> 1.75 per match; away 0+0+1+3 = 4 -> 1.00 per match.
    row = season_row(summary_table(make_matches()), 2025)
    assert row["home_ppg"] == pytest.approx(1.75)
    assert row["away_ppg"] == pytest.approx(1.00)
    assert row["points_advantage"] == pytest.approx(0.75)


def test_points_advantage_confidence_interval_2025():
    # Per-match point differences: 3, 3, 0, -3. Sample variance = 24.75 / 3 = 8.25.
    row = season_row(summary_table(make_matches()), 2025)
    half_width = 1.96 * math.sqrt(8.25) / math.sqrt(4)
    assert row["points_advantage_ci_low"] == pytest.approx(0.75 - half_width)
    assert row["points_advantage_ci_high"] == pytest.approx(0.75 + half_width)


def test_home_points_share_and_goals_2025():
    row = season_row(summary_table(make_matches()), 2025)
    assert row["home_points_share"] == pytest.approx(7 / 11)
    assert row["home_goals_pg"] == pytest.approx(1.00)   # (2+1+1+0) / 4
    assert row["away_goals_pg"] == pytest.approx(0.75)   # (0+0+1+2) / 4
    assert row["goal_advantage"] == pytest.approx(0.25)


def test_balanced_season_shows_no_advantage():
    row = season_row(summary_table(make_matches()), 2026)
    assert row["points_advantage"] == pytest.approx(0.0)
    assert row["home_points_share"] == pytest.approx(0.5)


def test_grouping_by_another_column():
    matches = make_matches().assign(period="all")
    table = summary_table(matches, by="period")
    assert table["period"].tolist() == ["all"]
    assert table.loc[0, "matches"] == 6
