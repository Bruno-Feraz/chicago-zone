"""Caricamento e aggregazione dati per l'app."""

from __future__ import annotations

import subprocess
import sys
from pathlib import Path

import pandas as pd

APP_ROOT = Path(__file__).resolve().parents[1]
if str(APP_ROOT) not in sys.path:
    sys.path.insert(0, str(APP_ROOT))

import config
from services.paths import PARQUET_DOWNLOAD_URL, PARQUET_PATH, PROJECT_X_ROOT


def _download_parquet(url: str, dest: Path) -> None:
    dest.parent.mkdir(parents=True, exist_ok=True)
    subprocess.run(["curl", "-sL", url, "-o", str(dest)], check=True, timeout=300)
    if not dest.exists() or dest.stat().st_size < 1_000_000:
        raise RuntimeError("Download parquet fallito o file troppo piccolo.")


def ensure_parquet() -> Path:
    if PARQUET_PATH.exists():
        return PARQUET_PATH
    if PARQUET_DOWNLOAD_URL:
        _download_parquet(PARQUET_DOWNLOAD_URL, PARQUET_PATH)
        return PARQUET_PATH
    raise FileNotFoundError(
        f"Dataset non trovato: {PARQUET_PATH}\n"
        "In locale: python main.py --phase prepare (nella cartella tesi)\n"
        "Online: includi data/crimes.parquet nel repo oppure imposta CRIMES_PARQUET_URL"
    )


def load_crimes_df() -> pd.DataFrame:
    path = ensure_parquet()
    df = pd.read_parquet(path)
    if not pd.api.types.is_datetime64_any_dtype(df[config.COL_DATE]):
        df[config.COL_DATE] = pd.to_datetime(df[config.COL_DATE], errors="coerce")
    return df


def filter_crimes(
    df: pd.DataFrame,
    date_from: pd.Timestamp | None = None,
    date_to: pd.Timestamp | None = None,
    primary_types: list[str] | None = None,
    districts: list[int] | None = None,
) -> pd.DataFrame:
    out = df.copy()
    if date_from is not None:
        out = out[out[config.COL_DATE] >= date_from]
    if date_to is not None:
        out = out[out[config.COL_DATE] <= date_to]
    if primary_types:
        out = out[out[config.COL_PRIMARY_TYPE].astype(str).isin(primary_types)]
    if districts:
        out = out[out[config.COL_DISTRICT].isin(districts)]
    return out
