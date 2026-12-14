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
from config import PROJECT_ROOT
from metrics import summary_table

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
    return 0


if __name__ == "__main__":
    sys.exit(main())
