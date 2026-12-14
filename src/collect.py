"""Download Série A match files from the BrazilianFootball/Data repository.

Source: https://github.com/BrazilianFootball/Data (MIT License,
(c) 2023 Igor Patrício Michels), DOI 10.5281/zenodo.15207727.

Files are saved byte-for-byte, unmodified, to data/raw/.

Usage (from the project root, with the virtual environment active):
    python src/collect.py                  # downloads the 2025 season
    python src/collect.py --season 2025 --overwrite
"""

import argparse
import json
import sys
from pathlib import Path

import requests

# Git branch (or commit SHA) of the source repository to download from.
SOURCE_REF = "main"
BASE_URL = (
    "https://raw.githubusercontent.com/BrazilianFootball/Data/"
    f"{SOURCE_REF}/results/processed"
)

# Resolve paths relative to this file, so the script works from any directory.
PROJECT_ROOT = Path(__file__).resolve().parent.parent
RAW_DIR = PROJECT_ROOT / "data" / "raw"

TIMEOUT_SECONDS = 30


def season_url(season: int) -> str:
    """Return the URL of the processed games file for one Série A season."""
    return f"{BASE_URL}/Serie_A_{season}_games.json"


def download_season(season: int, raw_dir: Path = RAW_DIR, overwrite: bool = False) -> Path:
    """Download one season's games file and return its local path.

    - Skips the download if the file already exists, unless overwrite=True.
    - Raises requests.HTTPError for non-2xx responses (e.g. 404).
    - Raises ValueError if the response is not a JSON object.
    - Writes to a temporary .part file first, so an interrupted download
      never leaves a truncated file under the final name.
    """
    target = raw_dir / f"Serie_A_{season}_games.json"

    if target.exists() and not overwrite:
        print(f"[skip] {target.name} already exists (use --overwrite to replace it)")
        return target

    raw_dir.mkdir(parents=True, exist_ok=True)

    url = season_url(season)
    print(f"[download] {url}")
    response = requests.get(url, timeout=TIMEOUT_SECONDS)
    response.raise_for_status()

    # Integrity check only (no cleaning): the body must parse as a JSON object.
    try:
        data = json.loads(response.content)
    except json.JSONDecodeError as error:
        raise ValueError(f"Response for season {season} is not valid JSON") from error
    if not isinstance(data, dict):
        raise ValueError(
            f"Expected a JSON object for season {season}, got {type(data).__name__}"
        )

    temp = target.with_name(target.name + ".part")
    try:
        temp.write_bytes(response.content)
        temp.replace(target)  # atomic rename on the same disk
    except BaseException:
        temp.unlink(missing_ok=True)  # never leave partial files behind
        raise

    size_kb = target.stat().st_size / 1024
    print(f"[ok] saved {target.name} ({size_kb:,.0f} KB, {len(data)} match records)")
    return target


def main() -> int:
    parser = argparse.ArgumentParser(description="Download Série A match data.")
    parser.add_argument(
        "--season", type=int, default=2025, help="season year (default: 2025)"
    )
    parser.add_argument(
        "--overwrite", action="store_true", help="replace the file if it already exists"
    )
    args = parser.parse_args()

    try:
        download_season(args.season, overwrite=args.overwrite)
    except requests.HTTPError as error:
        print(f"[error] HTTP {error.response.status_code} for season {args.season}: "
              f"{error.response.url}", file=sys.stderr)
        return 1
    except requests.RequestException as error:
        print(f"[error] network problem: {error}", file=sys.stderr)
        return 1
    except ValueError as error:
        print(f"[error] {error}", file=sys.stderr)
        return 1
    return 0


if __name__ == "__main__":
    sys.exit(main())
