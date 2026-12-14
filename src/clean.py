"""Turn raw season JSON files into one clean match-level table.

Input:  data/raw/Serie_A_{season}_games.json   (downloaded by src/collect.py)
Output: data/processed/matches.csv              (one row per match)

Usage (from the project root, with the virtual environment active):
    python src/clean.py                      # season 2025
    python src/clean.py --seasons 2024 2025  # several seasons
"""

import argparse
import json
import re
import sys
from pathlib import Path

import pandas as pd

PROJECT_ROOT = Path(__file__).resolve().parent.parent
RAW_DIR = PROJECT_ROOT / "data" / "raw"
PROCESSED_DIR = PROJECT_ROOT / "data" / "processed"

# "1 X 0", "1 x 2", " 2X1 " -> two captured groups of digits. Anything else is invalid.
SCORE_PATTERN = re.compile(r"^\s*(\d+)\s*[xX]\s*(\d+)\s*$")

POINTS = {"H": (3, 0), "D": (1, 1), "A": (0, 3)}  # (home points, away points)


def parse_score(result: str) -> tuple[int, int]:
    """Parse a score such as '2 X 1' into (home_goals, away_goals)."""
    match = SCORE_PATTERN.match(result)
    if match is None:
        raise ValueError(f"Unrecognised score format: {result!r}")
    return int(match.group(1)), int(match.group(2))


def match_outcome(home_goals: int, away_goals: int) -> str:
    """Classify a match from the home team's view: 'H' win, 'D' draw, 'A' away win."""
    if home_goals > away_goals:
        return "H"
    if home_goals < away_goals:
        return "A"
    return "D"


def outcome_points(outcome: str) -> tuple[int, int]:
    """Return (home_points, away_points) under the 3-1-0 points system."""
    return POINTS[outcome]


def load_raw_season(season: int, raw_dir: Path = RAW_DIR) -> dict:
    """Read one raw season file; tell the user how to get it if it is missing."""
    path = raw_dir / f"Serie_A_{season}_games.json"
    if not path.exists():
        raise FileNotFoundError(
            f"{path} not found. Run: python src/collect.py --season {season}"
        )
    return json.loads(path.read_text(encoding="utf-8"))


def season_to_dataframe(raw: dict, season: int) -> pd.DataFrame:
    """Build a one-row-per-match DataFrame from a raw season dictionary."""
    records = []
    for match_id, match in raw.items():
        try:
            home_goals, away_goals = parse_score(match["Result"])
        except ValueError as error:
            raise ValueError(f"Season {season}, match {match_id}: {error}") from error
        outcome = match_outcome(home_goals, away_goals)
        home_points, away_points = outcome_points(outcome)
        records.append(
            {
                "season": season,
                "match_id": match_id,
                "date": match["Date"],
                "stadium": match["Stadium"].strip(),
                "home_team": match["Home"].strip(),
                "away_team": match["Away"].strip(),
                "home_goals": home_goals,
                "away_goals": away_goals,
                "outcome": outcome,
                "home_points": home_points,
                "away_points": away_points,
            }
        )

    df = pd.DataFrame(records)
    # Explicit day/month/year format: never let pandas guess (01/06 is 1 June, not 6 Jan).
    df["date"] = pd.to_datetime(df["date"], format="%d/%m/%Y")
    return df


def validate_season(df: pd.DataFrame, season: int, expected_matches: int = 380,
                    expected_teams: int = 20) -> list[str]:
    """Return a list of human-readable problems. An empty list means all checks passed.

    Problems are reported, not fixed: each one must be investigated and documented.
    """
    problems = []

    if len(df) != expected_matches:
        problems.append(f"{len(df)} matches (expected {expected_matches})")

    if df["match_id"].duplicated().any():
        problems.append(f"duplicate match IDs: {sorted(df.loc[df['match_id'].duplicated(), 'match_id'])}")

    pairs = df[["home_team", "away_team"]]
    if pairs.duplicated().any():
        problems.append(f"repeated home/away fixtures: {pairs[pairs.duplicated()].values.tolist()}")

    self_play = df[df["home_team"] == df["away_team"]]
    if not self_play.empty:
        problems.append(f"team plays itself in matches {self_play['match_id'].tolist()}")

    teams = set(df["home_team"]) | set(df["away_team"])
    if len(teams) != expected_teams:
        problems.append(f"{len(teams)} teams (expected {expected_teams})")

    games_per_side = expected_teams - 1  # double round robin: 19 home + 19 away
    home_counts = df["home_team"].value_counts()
    away_counts = df["away_team"].value_counts()
    for team in sorted(teams):
        h, a = home_counts.get(team, 0), away_counts.get(team, 0)
        if (h, a) != (games_per_side, games_per_side):
            problems.append(f"{team}: {h} home / {a} away (expected {games_per_side} / {games_per_side})")

    # A season may end in the following calendar year (e.g. 2020 finished in Feb 2021).
    outside = df[~df["date"].dt.year.isin([season, season + 1])]
    if not outside.empty:
        problems.append(f"dates outside {season}-{season + 1}: matches {outside['match_id'].tolist()}")

    return problems


def load_matches(path: Path = PROCESSED_DIR / "matches.csv") -> pd.DataFrame:
    """Read the processed match table with the correct column types.

    CSV files store no types: without dtype, pandas would read match_id "001" as the
    integer 1, breaking the link to the raw JSON keys.
    """
    return pd.read_csv(path, dtype={"match_id": str}, parse_dates=["date"])


def main() -> int:
    parser = argparse.ArgumentParser(description="Build the clean match-level table.")
    parser.add_argument("--seasons", type=int, nargs="+", default=[2025],
                        help="season years to process (default: 2025)")
    args = parser.parse_args()

    frames = []
    for season in args.seasons:
        try:
            df = season_to_dataframe(load_raw_season(season), season)
        except (FileNotFoundError, ValueError) as error:
            print(f"[error] {error}", file=sys.stderr)
            return 1

        problems = validate_season(df, season)
        if problems:
            print(f"[warn] {season}: {len(problems)} validation issue(s)")
            for problem in problems:
                print(f"         - {problem}")
        else:
            print(f"[ok] {season}: {len(df)} matches, all checks passed")
        frames.append(df)

    matches = pd.concat(frames, ignore_index=True)
    PROCESSED_DIR.mkdir(parents=True, exist_ok=True)
    output = PROCESSED_DIR / "matches.csv"
    matches.to_csv(output, index=False, encoding="utf-8")
    print(f"[saved] {output.relative_to(PROJECT_ROOT)} ({len(matches)} rows)")
    return 0


if __name__ == "__main__":
    sys.exit(main())
