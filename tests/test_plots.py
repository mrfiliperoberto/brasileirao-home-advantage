"""Smoke tests for src/plots.py: each figure function runs and writes a PNG.

Visual quality is checked by looking at the figures; these tests only catch crashes
(e.g. a renamed column) before they reach the README.
"""

import pandas as pd

from test_metrics import make_matches  # reuse the small hand-checkable table

from metrics import compare_groups, summary_table
from plots import (
    plot_goals_per_match,
    plot_outcome_shares,
    plot_period_comparison,
    plot_points_advantage,
)


def test_figures_are_written(tmp_path):
    # tmp_path is a fresh temporary folder created by pytest for this test.
    matches = make_matches()
    seasons = summary_table(matches)

    outputs = [tmp_path / "a.png", tmp_path / "b.png", tmp_path / "c.png"]
    plot_points_advantage(seasons, overall=0.5, path=outputs[0])
    plot_outcome_shares(seasons, path=outputs[1])
    plot_goals_per_match(seasons, path=outputs[2])

    for path in outputs:
        assert path.exists() and path.stat().st_size > 0


def test_period_comparison_figure_is_written(tmp_path):
    # Same columns as compare_periods.run_comparisons, built from the small table.
    result = compare_groups(make_matches(), "season", 2025, 2026)
    comparisons = pd.DataFrame([{"comparison": "A", "role": "test", **result}])
    path = tmp_path / "period.png"
    plot_period_comparison(comparisons, path)
    assert path.exists() and path.stat().st_size > 0
