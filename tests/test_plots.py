"""Smoke tests for src/plots.py: each figure function runs and writes a PNG.

Visual quality is checked by looking at the figures; these tests only catch crashes
(e.g. a renamed column) before they reach the README.
"""

from test_metrics import make_matches  # reuse the small hand-checkable table

from metrics import summary_table
from plots import plot_goals_per_match, plot_outcome_shares, plot_points_advantage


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
