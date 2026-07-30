"""Path asset app — funziona in locale (repo tesi) e online (repo standalone)."""

from __future__ import annotations

import os
from pathlib import Path

PROJECT_X_ROOT = Path(__file__).resolve().parents[1]
TESI_ROOT = PROJECT_X_ROOT.parent

# Parquet: prima nella cartella app (deploy), poi nel progetto tesi (sviluppo)
_LOCAL_PARQUET = PROJECT_X_ROOT / "data" / "crimes.parquet"
_TESI_PARQUET = TESI_ROOT / "data" / "processed" / "crimes.parquet"
PARQUET_PATH = _LOCAL_PARQUET if _LOCAL_PARQUET.exists() else _TESI_PARQUET

# URL opzionale per scaricare i dati al primo avvio (Streamlit secrets / env)
PARQUET_DOWNLOAD_URL = os.environ.get("CRIMES_PARQUET_URL", "").strip()

MODEL_PATH = TESI_ROOT / "output" / "models" / "final_winner_XGBoost.joblib"
RISK_CSV = TESI_ROOT / "output" / "reports" / "results" / "risk_zone_timeslot.csv"
