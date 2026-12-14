"""Shared project settings: paths, study period and pinned data source."""

from pathlib import Path

PROJECT_ROOT = Path(__file__).resolve().parent.parent
RAW_DIR = PROJECT_ROOT / "data" / "raw"
PROCESSED_DIR = PROJECT_ROOT / "data" / "processed"

# Study period: Série A seasons 2013–2026 (range excludes its end value).
SEASONS = list(range(2013, 2027))

# Source: https://github.com/BrazilianFootball/Data (MIT License,
# (c) 2023 Igor Patrício Michels), DOI 10.5281/zenodo.15207727.
# Pinned to a specific commit (2026-12-09) so every run downloads identical files.
SOURCE_REPO = "BrazilianFootball/Data"
SOURCE_REF = "763aa75b1da7237d5185d2103845abb0fbc291e6"
