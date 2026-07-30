#!/usr/bin/env python3
"""Crea il parquet leggero da includere nel repo GitHub (~23 MB)."""

from __future__ import annotations

import sys
from pathlib import Path

import pandas as pd

TESI_ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(TESI_ROOT))

import config

SRC = TESI_ROOT / "data" / "processed" / "crimes.parquet"
DEST = Path(__file__).resolve().parents[1] / "data" / "crimes.parquet"

COLS = [
    config.COL_DATE,
    config.COL_PRIMARY_TYPE,
    config.COL_DISTRICT,
    config.COL_BEAT,
    config.COL_LAT,
    config.COL_LON,
    config.COL_YEAR,
    config.COL_TIME_SLOT,
    config.COL_HOUR,
]


def main() -> None:
    if not SRC.exists():
        raise SystemExit(f"Manca {SRC}. Esegui: python main.py --phase prepare")
    df = pd.read_parquet(SRC, columns=COLS)
    DEST.parent.mkdir(parents=True, exist_ok=True)
    df.to_parquet(DEST, compression="zstd", index=False)
    mb = DEST.stat().st_size / (1024 * 1024)
    print(f"Scritto {DEST} ({mb:.1f} MB, {len(df):,} righe)")


if __name__ == "__main__":
    main()
