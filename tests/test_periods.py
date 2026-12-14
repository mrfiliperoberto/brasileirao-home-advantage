"""Tests for src/periods.py: period boundaries, scope errors and count validation."""

import pandas as pd
import pytest

from clean import load_matches
from compare_periods import run_comparisons
from periods import (
    EXPECTED_COUNTS,
    RETURN_DATE,
    PeriodCountError,
    add_period,
    classify_period,
    validate_period_counts,
)


def test_return_date_value():
    assert RETURN_DATE == pd.Timestamp("2021-10-02")


@pytest.mark.parametrize(
    "season, date, expected",
    [
        (2021, "2021-10-01", "closed_doors"),     # last day before the return
        (2021, "2021-10-02", "partial_return"),   # first day of round 23
        (2021, "2021-05-29", "closed_doors"),     # start of season 2021
        (2021, "2021-12-09", "partial_return"),   # end of season 2021
        (2020, "2021-02-25", "closed_doors"),     # season 2020 played in Feb 2021
        (2020, "2020-08-08", "closed_doors"),
        (2019, "2019-12-08", "regular_periods"),
        (2022, "2022-04-09", "regular_periods"),
        (2013, "2013-05-25", "regular_periods"),
        (2026, "2026-12-02", "regular_periods"),
    ],
)
def test_classify_period(season, date, expected):
    assert classify_period(season, pd.Timestamp(date)) == expected


def test_season_decides_2020_even_after_return_date():
    # Defensive: a 2020-season match is closed_doors whatever its date.
    assert classify_period(2020, pd.Timestamp("2021-10-05")) == "closed_doors"


@pytest.mark.parametrize("season", [2012, 2027, 1999])
def test_season_outside_scope_raises(season):
    with pytest.raises(ValueError, match="outside the project scope"):
        classify_period(season, pd.Timestamp(f"{season}-06-01"))


def test_missing_date_in_2021_raises():
    with pytest.raises(ValueError, match="without a date"):
        classify_period(2021, pd.NaT)


def test_add_period_returns_copy():
    matches = pd.DataFrame({
        "season": [2019, 2021, 2021],
        "date": pd.to_datetime(["2019-06-01", "2021-10-01", "2021-10-02"]),
    })
    result = add_period(matches)
    assert result["period"].tolist() == ["regular_periods", "closed_doors", "partial_return"]
    assert "period" not in matches.columns  # input left unchanged


def test_validate_counts_passes_when_equal():
    matches = pd.DataFrame({"period": ["closed_doors"] * 2 + ["partial_return"]
                                      + ["regular_periods"] * 3})
    expected = {"closed_doors": 2, "partial_return": 1, "regular_periods": 3}
    assert validate_period_counts(matches, expected) == expected


def test_validate_counts_raises_with_expected_and_found():
    matches = pd.DataFrame({"period": ["closed_doors", "regular_periods"]})
    expected = {"closed_doors": 2, "partial_return": 1, "regular_periods": 1}
    with pytest.raises(PeriodCountError) as error:
        validate_period_counts(matches, expected)
    message = str(error.value)
    assert "closed_doors: expected 2, found 1" in message
    assert "partial_return: expected 1, found 0" in message


def test_counts_on_committed_dataset():
    # Data test: the committed match table must give the verified counts.
    matches = add_period(load_matches())
    assert len(matches) == 5319
    assert validate_period_counts(matches) == EXPECTED_COUNTS
    adjacent = matches["season"].isin([2019, 2022]).sum()
    assert adjacent == 760


def test_comparison_group_sizes_on_committed_dataset():
    # A, B, C use the pre-specified groups; C leaves out the 214 closed_doors 2021 matches.
    table = run_comparisons(load_matches()).set_index("comparison")
    assert list(table.index) == ["A", "B", "C"]
    assert (table.loc["A", "n_a"], table.loc["A", "n_b"]) == (594, 4559)
    assert (table.loc["B", "n_a"], table.loc["B", "n_b"]) == (594, 760)
    assert (table.loc["C", "n_a"], table.loc["C", "n_b"]) == (380, 4725)
    assert (table[["n_a_missing", "n_b_missing"]] == 0).all().all()
