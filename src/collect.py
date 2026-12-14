"""Download Série A match files from the BrazilianFootball/Data repository.

Source: https://github.com/BrazilianFootball/Data (MIT License,
(c) 2023 Igor Patrício Michels), DOI 10.5281/zenodo.15207727.

Files are saved byte-for-byte, unmodified, to data/raw/. The source commit
and study period are set in src/config.py.

Usage (from the project root, with the virtual environment active):
    python src/collect.py                       # all seasons in config.SEASONS
    python src/collect.py --seasons 2025        # one season
    python src/collect.py --seasons 2024 2025 --overwrite
"""

import argparse
import json
import sys
from pathlib import Path

import requests

from config import RAW_DIR, SEASONS, SOURCE_REF, SOURCE_REPO

BASE_URL = (
    f"https://raw.githubusercontent.com/{SOURCE_REPO}/{SOURCE_REF}/results/processed"
)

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
        "--seasons", type=int, nargs="+", default=SEASONS,
        help=f"season years (default: {SEASONS[0]}-{SEASONS[-1]})",
    )
    parser.add_argument(
        "--overwrite", action="store_true", help="replace files that already exist"
    )
    args = parser.parse_args()

    print(f"Source: {SOURCE_REPO} @ {SOURCE_REF[:7]}")
    failed = []
    for season in args.seasons:
        try:
            download_season(season, overwrite=args.overwrite)
        except requests.HTTPError as error:
            print(f"[error] HTTP {error.response.status_code} for season {season}: "
                  f"{error.response.url}", file=sys.stderr)
            failed.append(season)
        except requests.RequestException as error:
            print(f"[error] season {season}: network problem: {error}", file=sys.stderr)
            failed.append(season)
        except ValueError as error:
            print(f"[error] {error}", file=sys.stderr)
            failed.append(season)

    if failed:
        print(f"[summary] {len(failed)} of {len(args.seasons)} season(s) failed: {failed}",
              file=sys.stderr)
        return 1
    print(f"[summary] all {len(args.seasons)} season(s) available in {RAW_DIR.name}/")
    return 0


if __name__ == "__main__":
    sys.exit(main())
