#!/usr/bin/env python3
"""Pre-aggrega i dati crimini in JSON leggero per l'app React (GitHub Pages)."""

from __future__ import annotations

import json
import sys
from pathlib import Path

import pandas as pd

APP_ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(APP_ROOT))

import config

PARQUET = APP_ROOT / "data" / "crimes.parquet"
GEOJSON_SRC = APP_ROOT / "data" / "chicago_police_districts.geojson"
OUT_DIR = APP_ROOT / "web" / "public" / "data"

CRIME_TYPES = [
    "THEFT",
    "BATTERY",
    "CRIMINAL DAMAGE",
    "ASSAULT",
    "MOTOR VEHICLE THEFT",
    "ROBBERY",
    "BURGLARY",
]

CRIME_LABELS = {
    "ALL": "Tutti i tipi",
    "THEFT": "Furti",
    "BATTERY": "Batterie / aggressioni",
    "CRIMINAL DAMAGE": "Danni criminali",
    "ASSAULT": "Assalti",
    "MOTOR VEHICLE THEFT": "Furti d'auto",
    "ROBBERY": "Rapine",
    "BURGLARY": "Scassi",
}

SLOT_LABELS = {
    "ALL": "Tutto il giorno",
    "00-05 Notte": "Notte (00–05)",
    "06-09 Mattina": "Mattina (06–09)",
    "10-13 Mattina/Pranzo": "Mattina / pranzo (10–13)",
    "14-17 Pomeriggio": "Pomeriggio (14–17)",
    "18-21 Sera": "Sera (18–21)",
    "22-23 Notte precoce": "Tarda sera (22–23)",
}


def main() -> None:
    if not PARQUET.exists():
        raise SystemExit(f"Manca {PARQUET}. Esegui scripts/prepare_online_data.py")

    df = pd.read_parquet(
        PARQUET,
        columns=[
            config.COL_DISTRICT,
            config.COL_PRIMARY_TYPE,
            config.COL_TIME_SLOT,
            config.COL_YEAR,
        ],
    )
    df = df.dropna(subset=[config.COL_DISTRICT])
    df[config.COL_DISTRICT] = df[config.COL_DISTRICT].astype(int)
    df[config.COL_PRIMARY_TYPE] = df[config.COL_PRIMARY_TYPE].astype(str)
    df[config.COL_TIME_SLOT] = df[config.COL_TIME_SLOT].astype(str)

    # Ultimi 3 anni disponibili (più rilevanti per il consumer)
    years = sorted(df[config.COL_YEAR].dropna().astype(int).unique())
    year_from = years[-3] if len(years) >= 3 else years[0]
    year_to = years[-1]
    df = df[(df[config.COL_YEAR] >= year_from) & (df[config.COL_YEAR] <= year_to)]
    df = df[df[config.COL_PRIMARY_TYPE].isin(CRIME_TYPES)]

    # Conteggio base: district × type × slot
    g = (
        df.groupby([config.COL_DISTRICT, config.COL_PRIMARY_TYPE, config.COL_TIME_SLOT], observed=True)
        .size()
        .rename("n")
        .reset_index()
    )

    districts = sorted(g[config.COL_DISTRICT].unique().tolist())
    slots = [s for s in SLOT_LABELS if s != "ALL"]
    types = list(CRIME_TYPES)

    # Matrice: key "TYPE|SLOT" -> {district: count}
    # Include ALL|ALL, TYPE|ALL, ALL|SLOT
    matrices: dict[str, dict[str, int]] = {}

    def put(key: str, dist: int, n: int) -> None:
        matrices.setdefault(key, {})
        matrices[key][str(dist)] = matrices[key].get(str(dist), 0) + int(n)

    for _, row in g.iterrows():
        d = int(row[config.COL_DISTRICT])
        t = row[config.COL_PRIMARY_TYPE]
        s = row[config.COL_TIME_SLOT]
        n = int(row["n"])
        put(f"{t}|{s}", d, n)
        put(f"{t}|ALL", d, n)
        put(f"ALL|{s}", d, n)
        put("ALL|ALL", d, n)

    # Assicura che ogni distretto abbia 0 dove manca
    for key, counts in matrices.items():
        for d in districts:
            counts.setdefault(str(d), 0)

    payload = {
        "meta": {
            "year_from": int(year_from),
            "year_to": int(year_to),
            "n_events": int(len(df)),
            "source": "Chicago Police Department — Crimes 2001 to Present",
        },
        "districts": districts,
        "crime_types": [
            {"id": k, "label": CRIME_LABELS[k]} for k in ["ALL", *types]
        ],
        "time_slots": [
            {"id": k, "label": SLOT_LABELS[k]} for k in SLOT_LABELS
        ],
        "counts": matrices,
    }

    OUT_DIR.mkdir(parents=True, exist_ok=True)
    stats_path = OUT_DIR / "stats.json"
    stats_path.write_text(json.dumps(payload, separators=(",", ":")), encoding="utf-8")

    # Copia GeoJSON distretti (già normalizzato)
    import shutil

    if not GEOJSON_SRC.exists():
        raise SystemExit(f"Manca {GEOJSON_SRC}")
    shutil.copy(GEOJSON_SRC, OUT_DIR / "districts.geojson")

    mb = stats_path.stat().st_size / 1024
    print(f"Scritto {stats_path} ({mb:.1f} KB)")
    print(f"Anni {year_from}–{year_to}, {len(df):,} eventi, {len(districts)} distretti")
    print(f"Combinazioni conteggio: {len(matrices)}")


if __name__ == "__main__":
    main()
