"""Compare the points advantage between crowd-policy periods (comparisons A, B, C).

Pre-specified comparisons (defined before any group result was computed):

- A (main comparison):            closed_doors vs regular_periods.
- B (descriptive control for the time trend): closed_doors vs the adjacent seasons
  2019 + 2022 (760 matches).
- C (sensitivity analysis):       season 2020 only (380) vs every match outside the
  closed_doors period, i.e. regular_periods + partial_return (4,725). The 214
  closed_doors matches of season 2021 belong to neither group (decided 2026-12-14),
  so that no-fans matches are not mixed into the comparison group.

All three are descriptive. They show differences observed in the data; none of them
can show that the absence of fans caused a difference (other things changed at the
same time: calendar, fixture congestion, travel, refereeing and VAR, team strength).

Direction: difference = group_a - group_b (see metrics.compare_groups).

The period counts are validated first; any mismatch stops the script (PeriodCountError).

Usage (from the project root, with the virtual environment active):
    python src/compare_periods.py
Output: data/processed/period_comparisons.csv
"""

import sys

import pandas as pd

from clean import load_matches
from config import PROCESSED_DIR, PROJECT_ROOT
from metrics import add_match_columns, compare_groups
from periods import (
    CLOSED_DOORS,
    REGULAR_PERIODS,
    add_period,
    validate_period_counts,
)

ADJACENT_SEASONS = [2019, 2022]

# id, role, group_a label, group_b label, expected sizes (n_a, n_b).
COMPARISONS = [
    ("A", "main comparison", CLOSED_DOORS, REGULAR_PERIODS, (594, 4559)),
    ("B", "descriptive control for time trend", CLOSED_DOORS, "seasons_2019_2022",
     (594, 760)),
    ("C", "sensitivity analysis", "season_2020", "not_closed_doors", (380, 4725)),
]


class ComparisonSizeError(ValueError):
    """Raised when a comparison group does not have the verified number of matches."""


def comparison_groups(matches: pd.DataFrame) -> pd.DataFrame:
    """Return a copy with one label column per comparison (A, B, C).

    A row that belongs to neither group of a comparison gets <NA> and is left out.
    """
    is_closed = matches["period"] == CLOSED_DOORS
    is_adjacent = matches["season"].isin(ADJACENT_SEASONS)
    is_2020 = matches["season"] == 2020

    def labels(pairs) -> pd.Series:
        column = pd.Series(pd.NA, index=matches.index, dtype="object")
        for mask, label in pairs:
            column[mask] = label
        return column

    return matches.assign(
        group_A=labels([(is_closed, CLOSED_DOORS),
                        (matches["period"] == REGULAR_PERIODS, REGULAR_PERIODS)]),
        group_B=labels([(is_closed, CLOSED_DOORS),
                        (is_adjacent, "seasons_2019_2022")]),
        # 2021 closed_doors matches are in neither C group.
        group_C=labels([(is_2020, "season_2020"),
                        (~is_closed, "not_closed_doors")]),
    )


def run_comparisons(matches: pd.DataFrame) -> pd.DataFrame:
    """Validate counts, then compute comparisons A, B and C (one row each)."""
    with_period = add_period(matches)
    validate_period_counts(with_period)
    labelled = comparison_groups(add_match_columns(with_period))

    rows = []
    for comparison_id, role, group_a, group_b, (size_a, size_b) in COMPARISONS:
        result = compare_groups(labelled, f"group_{comparison_id}", group_a, group_b)
        found = (result["n_a"] + result["n_a_missing"],
                 result["n_b"] + result["n_b_missing"])
        if found != (size_a, size_b):
            raise ComparisonSizeError(
                f"Comparison {comparison_id}: expected group sizes {(size_a, size_b)}, "
                f"found {found}."
            )
        rows.append({"comparison": comparison_id, "role": role, **result})

    table = pd.DataFrame(rows).drop(columns=["column", "value"])
    first = ["comparison", "role", "group_a", "n_a", "n_a_missing", "mean_a", "se_a",
             "group_b", "n_b", "n_b_missing", "mean_b", "se_b",
             "difference", "se_difference", "ci_low", "ci_high", "ci_available"]
    return table[first]


def main() -> int:
    try:
        matches = load_matches()
    except FileNotFoundError:
        print("[error] data/processed/matches.csv not found. Run: python src/clean.py",
              file=sys.stderr)
        return 1

    counts = validate_period_counts(add_period(matches))  # raises on mismatch
    print("[ok] period counts match the verified values:")
    for period, n in counts.items():
        print(f"  {period:<16} {n:>5}")
    print(f"  {'total':<16} {sum(counts.values()):>5}")

    table = run_comparisons(matches)
    output = PROCESSED_DIR / "period_comparisons.csv"
    table.to_csv(output, index=False, float_format="%.4f")

    print("\nPoints advantage (home - away points per match); "
          "difference = group_a - group_b; 95% CI (normal approx., independent matches)")
    for row in table.itertuples():
        print(f"\n{row.comparison} ({row.role})")
        print(f"  {row.group_a:<18} n={row.n_a:<5} mean={row.mean_a:.3f}"
              f"  (missing: {row.n_a_missing})")
        print(f"  {row.group_b:<18} n={row.n_b:<5} mean={row.mean_b:.3f}"
              f"  (missing: {row.n_b_missing})")
        print(f"  observed difference {row.difference:+.3f}  "
              f"95% CI [{row.ci_low:+.3f}, {row.ci_high:+.3f}]")
    print(f"\n[saved] {output.relative_to(PROJECT_ROOT)} ({len(table)} rows)")
    print("Descriptive comparisons only: they do not show that crowds caused a difference.")
    return 0


if __name__ == "__main__":
    sys.exit(main())
