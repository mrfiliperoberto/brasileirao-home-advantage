"""Home-advantage indicators computed from the clean match table.

All indicators are from the home team's point of view, per group (default: season):

- home_win_rate, draw_rate, away_win_rate: share of matches with each outcome.
- home_ppg, away_ppg: points per match (3-1-0) for home and away teams.
- points_advantage (primary metric): home_ppg - away_ppg. 0 = no home advantage.
  With a 95% confidence interval (normal approximation, treating matches as
  independent): mean per-match point difference +/- 1.96 * SD / sqrt(n).
- home_points_share: home points / all points awarded. 0.5 = no home advantage.
  Note: also affected by the draw rate (a draw awards 2 points, a decisive match 3).
- home_goals_pg, away_goals_pg, goal_advantage: goals per match and their difference.

Usage (from the project root, with the virtual environment active):
    python src/metrics.py
"""

import math
import sys

import pandas as pd

from clean import load_matches
from config import PROCESSED_DIR, PROJECT_ROOT

Z_95 = 1.96  # standard normal quantile for a two-sided 95% interval


def add_match_columns(matches: pd.DataFrame) -> pd.DataFrame:
    """Return a copy with per-match helper columns used by summary_table."""
    return matches.assign(
        home_win=matches["outcome"] == "H",
        draw=matches["outcome"] == "D",
        away_win=matches["outcome"] == "A",
        point_diff=matches["home_points"] - matches["away_points"],  # +3, 0 or -3
        goal_diff=matches["home_goals"] - matches["away_goals"],
    )


def summary_table(matches: pd.DataFrame, by: str = "season") -> pd.DataFrame:
    """Compute the home-advantage indicators for each group in column `by`."""
    m = add_match_columns(matches)
    table = m.groupby(by).agg(
        matches=("match_id", "size"),
        home_win_rate=("home_win", "mean"),  # mean of True/False = share of True
        draw_rate=("draw", "mean"),
        away_win_rate=("away_win", "mean"),
        home_ppg=("home_points", "mean"),
        away_ppg=("away_points", "mean"),
        point_diff_sd=("point_diff", "std"),
        home_points_total=("home_points", "sum"),
        away_points_total=("away_points", "sum"),
        home_goals_pg=("home_goals", "mean"),
        away_goals_pg=("away_goals", "mean"),
    )

    table["points_advantage"] = table["home_ppg"] - table["away_ppg"]
    standard_error = table["point_diff_sd"] / table["matches"].map(math.sqrt)
    table["points_advantage_ci_low"] = table["points_advantage"] - Z_95 * standard_error
    table["points_advantage_ci_high"] = table["points_advantage"] + Z_95 * standard_error
    table["home_points_share"] = table["home_points_total"] / (
        table["home_points_total"] + table["away_points_total"]
    )
    table["goal_advantage"] = table["home_goals_pg"] - table["away_goals_pg"]

    columns = [
        "matches", "home_win_rate", "draw_rate", "away_win_rate",
        "home_ppg", "away_ppg", "points_advantage",
        "points_advantage_ci_low", "points_advantage_ci_high",
        "home_points_share", "home_goals_pg", "away_goals_pg", "goal_advantage",
    ]
    return table[columns].reset_index()


def compare_groups(df: pd.DataFrame, column: str, group_a, group_b,
                   value: str = "point_diff") -> dict:
    """Compare the mean of `value` between two groups of rows.

    Groups are the rows where df[column] == group_a and df[column] == group_b; other
    rows are ignored. By default `value` is the per-match point difference (home - away
    points), whose mean is the points advantage.

    Direction convention: difference = mean(group_a) - mean(group_b).
    A positive difference means a larger points advantage in group_a.

    Standard error of the difference: sqrt(sd_a^2 / n_a + sd_b^2 / n_b), each group with
    its own sample SD (no equal-variance assumption). 95% CI = difference +/- 1.96 * SE
    (normal approximation, matches treated as independent - see PROJECT_LOG for why
    this is optimistic).

    Missing values in `value` are not used but are counted and returned
    (n_a_missing, n_b_missing); n_a and n_b are the observations actually used.

    Raises ValueError if group_a equals group_b, if a group has no rows, or if a group
    has no non-missing value. If a group has a single usable value its SD is undefined:
    se and CI are NaN and ci_available is False.
    """
    if group_a == group_b:
        raise ValueError(f"group_a and group_b are the same ({group_a!r}).")
    if value == "point_diff" and value not in df.columns:
        df = add_match_columns(df)

    result = {"column": column, "group_a": group_a, "group_b": group_b, "value": value}
    stats = {}
    for name, group in (("a", group_a), ("b", group_b)):
        values = df.loc[df[column] == group, value]
        if values.empty:
            raise ValueError(f"Group {group!r} has no rows in column {column!r}.")
        used = values.dropna()
        if used.empty:
            raise ValueError(f"Group {group!r}: all {len(values)} values of "
                             f"{value!r} are missing.")
        n = len(used)
        se = used.std() / math.sqrt(n) if n > 1 else math.nan  # sample SD (ddof=1)
        stats[name] = (used.mean(), se)
        result[f"n_{name}"] = n
        result[f"n_{name}_missing"] = len(values) - n
        result[f"mean_{name}"] = used.mean()
        result[f"se_{name}"] = se

    (mean_a, se_a), (mean_b, se_b) = stats["a"], stats["b"]
    difference = mean_a - mean_b
    se_difference = math.sqrt(se_a**2 + se_b**2)  # NaN if either se is NaN
    result["difference"] = difference
    result["se_difference"] = se_difference
    result["ci_low"] = difference - Z_95 * se_difference
    result["ci_high"] = difference + Z_95 * se_difference
    result["ci_available"] = not math.isnan(se_difference)
    return result


def main() -> int:
    try:
        matches = load_matches()
    except FileNotFoundError:
        print("[error] data/processed/matches.csv not found. Run: python src/clean.py",
              file=sys.stderr)
        return 1

    seasons = summary_table(matches, by="season")
    output = PROCESSED_DIR / "season_metrics.csv"
    seasons.to_csv(output, index=False, float_format="%.4f")

    view = seasons[["season", "matches", "home_win_rate", "draw_rate", "away_win_rate",
                    "points_advantage", "points_advantage_ci_low",
                    "points_advantage_ci_high", "home_points_share", "goal_advantage"]]
    print(view.round(3).to_string(index=False))
    print(f"[saved] {output.relative_to(PROJECT_ROOT)} ({len(seasons)} rows)")
    return 0


if __name__ == "__main__":
    sys.exit(main())
