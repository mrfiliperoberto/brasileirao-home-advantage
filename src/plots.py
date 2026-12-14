"""Create the project's figures from the clean match table.

Output: PNG files in outputs/figures/ (for the README and the presentation).

Usage (from the project root, with the virtual environment active):
    python src/plots.py
"""

import sys
from pathlib import Path

import matplotlib

matplotlib.use("Agg")  # draw to files only; no window needed
import matplotlib.pyplot as plt
import pandas as pd
from matplotlib.ticker import PercentFormatter

from clean import load_matches
from compare_periods import run_comparisons
from config import PROJECT_ROOT
from metrics import Z_95, summary_table

FIGURES_DIR = PROJECT_ROOT / "outputs" / "figures"

# Colours (checked for colour-blind separation): home = blue, away = orange,
# draw = neutral grey. Text never uses the series colours.
HOME = "#257de0"
AWAY = "#f47230"
DRAW = "#b5b5b5"
TEXT = "#191919"
TEXT_MUTED = "#666666"
GRID = "#e6e6e6"

SOURCE_NOTE = (
    "Source: BrazilianFootball/Data (CBF match reports), Série A 2013–2026; "
    "380 matches per season (2016: 379)."
)


def style_axes(ax: plt.Axes) -> None:
    """Quiet chart chrome: no box, light horizontal grid behind the data."""
    for side in ("top", "right", "left"):
        ax.spines[side].set_visible(False)
    ax.spines["bottom"].set_color(TEXT_MUTED)
    ax.tick_params(colors=TEXT_MUTED, labelcolor=TEXT, length=0)
    ax.grid(axis="y", color=GRID, linewidth=0.8)
    ax.set_axisbelow(True)


def add_titles(fig: plt.Figure, title: str, subtitle: str) -> None:
    fig.text(0.06, 0.95, title, fontsize=13, fontweight="bold", color=TEXT, va="top")
    fig.text(0.06, 0.895, subtitle, fontsize=10, color=TEXT_MUTED, va="top")
    fig.text(0.06, 0.02, SOURCE_NOTE, fontsize=8, color=TEXT_MUTED)


def save(fig: plt.Figure, path: Path) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    fig.savefig(path, dpi=150, facecolor="white")
    plt.close(fig)  # free memory; important when making many figures
    print(f"[saved] {path.relative_to(PROJECT_ROOT) if path.is_relative_to(PROJECT_ROOT) else path}")


def plot_points_advantage(seasons: pd.DataFrame, overall: float, path: Path) -> None:
    """Points advantage per season with 95% confidence intervals."""
    fig, ax = plt.subplots(figsize=(9, 5.2))
    fig.subplots_adjust(left=0.08, right=0.90, top=0.80, bottom=0.14)

    x = seasons["season"]
    y = seasons["points_advantage"]
    lower = y - seasons["points_advantage_ci_low"]
    upper = seasons["points_advantage_ci_high"] - y

    ax.axvspan(2019.5, 2020.5, color="#f2f2f2", zorder=0)
    ax.text(2020, 1.36, "COVID-19 season\nAug 2020–Feb 2021", ha="center", va="top",
            fontsize=8, color=TEXT_MUTED)
    ax.axhline(overall, color=TEXT_MUTED, linewidth=1, linestyle=(0, (4, 3)))
    ax.text(2026.6, overall, f"2013–2026\noverall {overall:.2f}", va="center",
            fontsize=8, color=TEXT_MUTED, clip_on=False)

    ax.errorbar(x, y, yerr=[lower, upper], fmt="none", ecolor=HOME, alpha=0.35,
                elinewidth=6, capsize=0)
    ax.plot(x, y, color=HOME, linewidth=2, marker="o", markersize=6,
            markeredgecolor="white", markeredgewidth=1.5)

    ax.set_xticks(x)
    ax.set_xlim(2012.5, 2026.5)
    ax.set_ylim(0, 1.4)  # the x-axis line is the zero (no advantage) baseline
    ax.set_ylabel("Points per match: home − away", color=TEXT)
    style_axes(ax)
    add_titles(
        fig,
        "Home teams earned more points per match than away teams in every season",
        "Points advantage (3-1-0 system) per Série A season; "
        "bars show approximate 95% confidence intervals",
    )
    save(fig, path)


def plot_outcome_shares(seasons: pd.DataFrame, path: Path) -> None:
    """Stacked shares of home wins, draws and away wins per season."""
    fig, ax = plt.subplots(figsize=(9, 5.2))
    fig.subplots_adjust(left=0.08, right=0.97, top=0.78, bottom=0.14)

    x = seasons["season"]
    parts = [
        ("Home win", seasons["home_win_rate"], HOME),
        ("Draw", seasons["draw_rate"], DRAW),
        ("Away win", seasons["away_win_rate"], AWAY),
    ]
    bottom = pd.Series(0.0, index=seasons.index)
    for label, share, colour in parts:
        ax.bar(x, share, bottom=bottom, color=colour, label=label, width=0.75,
               edgecolor="white", linewidth=1.5)
        bottom += share

    ax.axhline(0.5, color=TEXT, linewidth=0.8, linestyle=(0, (4, 3)))
    ax.set_xticks(x)
    ax.set_ylim(0, 1)
    ax.yaxis.set_major_formatter(PercentFormatter(1.0))
    ax.set_ylabel("Share of matches", color=TEXT)
    style_axes(ax)
    ax.legend(ncol=3, loc="lower left", bbox_to_anchor=(0, 1.0), frameon=False,
              labelcolor=TEXT, handlelength=1.2)
    add_titles(
        fig,
        "Home wins were the most common result in every season",
        "Share of home wins, draws and away wins per season (dashed line = 50%)",
    )
    save(fig, path)


def plot_goals_per_match(seasons: pd.DataFrame, path: Path) -> None:
    """Average goals per match scored by home and away teams."""
    fig, ax = plt.subplots(figsize=(9, 5.2))
    fig.subplots_adjust(left=0.08, right=0.90, top=0.80, bottom=0.14)

    x = seasons["season"]
    for column, label, colour in [("home_goals_pg", "Home", HOME),
                                  ("away_goals_pg", "Away", AWAY)]:
        y = seasons[column]
        ax.plot(x, y, color=colour, linewidth=2, marker="o", markersize=6,
                markeredgecolor="white", markeredgewidth=1.5)
        ax.text(x.iloc[-1] + 0.3, y.iloc[-1], f"{label}  {y.iloc[-1]:.2f}",
                va="center", fontsize=9, color=TEXT)

    ax.set_xticks(x)
    ax.set_xlim(2012.5, 2026.5)
    ax.set_ylim(0, 1.8)
    ax.set_ylabel("Goals per match", color=TEXT)
    style_axes(ax)
    add_titles(
        fig,
        "Home teams scored more goals per match than away teams in every season",
        "Average goals per match scored by the home and the away team",
    )
    save(fig, path)


GROUP_LABELS = {
    "closed_doors": "Closed doors\n(2020 season + 2021 to 1 Oct)",
    "regular_periods": "Regular periods\n(2013–2019, 2022–2026)",
    "seasons_2019_2022": "Adjacent seasons\n(2019 + 2022)",
    "season_2020": "2020 season only",
    "not_closed_doors": "All matches outside closed doors\n(regular + 2021 partial return)",
}
PANEL_TITLES = {
    "A": "A · Main comparison",
    "B": "B · Descriptive control for the time trend",
    "C": "C · Sensitivity analysis (2021 closed-doors matches excluded)",
}
# Title chosen after checking period_comparisons: true for A; B and C stated in subtitle.
PERIOD_TITLE = "Home points advantage was lower in the closed-doors period than in regular periods"
PERIOD_SUBTITLE = (
    "Points per match, home − away, with approximate 95% CIs. "
    "Difference = upper − lower group; its CI includes zero in B and C.\n"
    "Groups differ in size, seasons and composition; a descriptive comparison, not a causal one."
)


def plot_period_comparison(comparisons: pd.DataFrame, path: Path,
                           title: str = PERIOD_TITLE) -> None:
    """One panel per comparison: both groups' points advantage with 95% CIs and n,
    plus the difference (group_a − group_b) with its CI."""
    fig, axes = plt.subplots(len(comparisons), 1, figsize=(10, 7.4),
                             sharex=True, squeeze=False)
    fig.subplots_adjust(left=0.30, right=0.76, top=0.82, bottom=0.11, hspace=0.75)

    for ax, row in zip(axes[:, 0], comparisons.itertuples()):
        groups = [(row.group_a, row.n_a, row.mean_a, row.se_a),
                  (row.group_b, row.n_b, row.mean_b, row.se_b)]
        for y, (group, n, mean, se) in zip([1, 0], groups):
            ax.errorbar(mean, y, xerr=Z_95 * se, fmt="o", color=HOME, ecolor=HOME,
                        elinewidth=2, capsize=0, markersize=7,
                        markeredgecolor="white", markeredgewidth=1.5)
            ax.text(mean, y + 0.32, f"{mean:.2f}", ha="center", fontsize=8, color=TEXT)
        ax.set_yticks([1, 0])
        ax.set_yticklabels([f"{GROUP_LABELS.get(str(g), str(g))}  n={n:,}"
                            for g, n, _, _ in groups], fontsize=8.5)
        ax.set_ylim(-0.6, 1.7)
        ax.set_title(PANEL_TITLES.get(row.comparison, row.comparison), loc="left",
                     fontsize=9.5, fontweight="bold", color=TEXT)
        ci = (f"95% CI [{row.ci_low:+.2f}, {row.ci_high:+.2f}]" if row.ci_available
              else "95% CI not available")
        ax.text(1.03, 0.5, f"Difference (upper − lower)\n{row.difference:+.2f}\n{ci}",
                transform=ax.transAxes, va="center", fontsize=8.5, color=TEXT)
        style_axes(ax)
        ax.grid(axis="y", visible=False)
        ax.grid(axis="x", color=GRID, linewidth=0.8)

    last = axes[-1, 0]
    last.set_xlim(0, 1.1)  # the left edge is zero: no home advantage
    last.set_xlabel("Points per match: home − away", color=TEXT)
    fig.text(0.02, 0.975, title, fontsize=12.5, fontweight="bold", color=TEXT, va="top")
    fig.text(0.02, 0.935, PERIOD_SUBTITLE, fontsize=9, color=TEXT_MUTED, va="top")
    fig.text(0.02, 0.015, SOURCE_NOTE + " Period dates: see src/periods.py.",
             fontsize=7.5, color=TEXT_MUTED)
    save(fig, path)


def main() -> int:
    try:
        matches = load_matches()
    except FileNotFoundError:
        print("[error] data/processed/matches.csv not found. Run: python src/clean.py",
              file=sys.stderr)
        return 1

    seasons = summary_table(matches, by="season")
    overall = summary_table(matches.assign(period="all"), by="period")
    overall_advantage = overall.loc[0, "points_advantage"]

    plot_points_advantage(seasons, overall_advantage, FIGURES_DIR / "points_advantage.png")
    plot_outcome_shares(seasons, FIGURES_DIR / "outcome_shares.png")
    plot_goals_per_match(seasons, FIGURES_DIR / "goals_per_match.png")
    plot_period_comparison(run_comparisons(matches),  # validates period counts first
                           FIGURES_DIR / "period_comparison.png")
    return 0


if __name__ == "__main__":
    sys.exit(main())
