"""Mappe coropletiche per Police District (distretti) Chicago."""

from __future__ import annotations

import json
import subprocess
import sys
from functools import lru_cache
from pathlib import Path

import geopandas as gpd
import pandas as pd
import plotly.express as px
from shapely.geometry import MultiPoint

APP_ROOT = Path(__file__).resolve().parents[1]
if str(APP_ROOT) not in sys.path:
    sys.path.insert(0, str(APP_ROOT))

import config

DATA_DIR = Path(__file__).resolve().parents[1] / "data"
OFFICIAL_GEOJSON = DATA_DIR / "chicago_police_districts.geojson"
DERIVED_GEOJSON = DATA_DIR / "districts_from_crimes.geojson"

# API Socrata v3 — include geometrie MultiPolygon (export classico è vuoto)
OFFICIAL_GEOJSON_URL = (
    "https://data.cityofchicago.org/api/v3/views/fthy-xz3r/query.geojson"
)

CHICAGO_LAT_MIN, CHICAGO_LAT_MAX = 41.60, 42.10
CHICAGO_LON_MIN, CHICAGO_LON_MAX = -87.95, -87.50


def filter_valid_coords(crimes: pd.DataFrame) -> pd.DataFrame:
    """Rimuove coordinate mancanti o fuori area Chicago (outlier nel dataset)."""
    df = crimes.dropna(subset=[config.COL_DISTRICT, config.COL_LAT, config.COL_LON]).copy()
    lat = df[config.COL_LAT]
    lon = df[config.COL_LON]
    mask = lat.between(CHICAGO_LAT_MIN, CHICAGO_LAT_MAX) & lon.between(
        CHICAGO_LON_MIN, CHICAGO_LON_MAX
    )
    return df.loc[mask]


def _geometry_within_chicago(geom) -> bool:
    if geom is None or geom.is_empty:
        return False
    minx, miny, maxx, maxy = geom.bounds
    return (
        miny >= CHICAGO_LAT_MIN - 0.05
        and maxy <= CHICAGO_LAT_MAX + 0.05
        and minx >= CHICAGO_LON_MIN - 0.05
        and maxx <= CHICAGO_LON_MAX + 0.05
    )


def _gdf_looks_valid(gdf: gpd.GeoDataFrame) -> bool:
    if gdf is None or gdf.empty or "district" not in gdf.columns:
        return False
    geoms = gdf.geometry.dropna()
    if len(geoms) < 5:
        return False
    types = set(geoms.geom_type)
    if not types.intersection({"Polygon", "MultiPolygon"}):
        return False
    return all(_geometry_within_chicago(g) for g in geoms)


def _normalize_official_gdf(gdf: gpd.GeoDataFrame) -> gpd.GeoDataFrame:
    work = gdf.copy()
    if work.crs is None:
        work = work.set_crs("EPSG:4326")
    elif str(work.crs) != "EPSG:4326":
        work = work.to_crs("EPSG:4326")

    if "district" not in work.columns:
        for c in ("dist_num", "DIST_NUM", "DISTRICT", "District"):
            if c in work.columns:
                work = work.rename(columns={c: "district"})
                break
        if "district" not in work.columns:
            for c in work.columns:
                if c != "geometry" and "dist" in str(c).lower():
                    work = work.rename(columns={c: "district"})
                    break

    work["district"] = pd.to_numeric(work["district"], errors="coerce")
    work = work.dropna(subset=["district", "geometry"])
    work["district"] = work["district"].astype(int)

    # District 31 ha più poligoni disgiunti nel dataset ufficiale
    work = work.dissolve(by="district", as_index=False, aggfunc="first")
    work["district_label"] = work["district"].apply(lambda d: f"District {d}")
    return work[["district", "district_label", "geometry"]]


def download_official_districts(dest: Path | None = None) -> Path:
    """Scarica confini ufficiali Police District da Chicago Data Portal."""
    dest = dest or OFFICIAL_GEOJSON
    dest.parent.mkdir(parents=True, exist_ok=True)
    try:
        gdf = gpd.read_file(OFFICIAL_GEOJSON_URL)
    except Exception:
        subprocess.run(
            ["curl", "-sL", OFFICIAL_GEOJSON_URL, "-o", str(dest)],
            check=True,
            timeout=90,
        )
        if dest.stat().st_size < 5000:
            raise RuntimeError("Download GeoJSON distretti troppo piccolo o incompleto.")
        gdf = gpd.read_file(dest)
    gdf = _normalize_official_gdf(gdf)
    if not _gdf_looks_valid(gdf):
        raise RuntimeError("GeoJSON distretti scaricato non valido.")
    gdf.to_file(dest, driver="GeoJSON")
    return dest


def _load_official_geojson() -> gpd.GeoDataFrame | None:
    if not OFFICIAL_GEOJSON.exists() or OFFICIAL_GEOJSON.stat().st_size < 5000:
        try:
            download_official_districts()
        except Exception:
            return None
    try:
        gdf = _normalize_official_gdf(gpd.read_file(OFFICIAL_GEOJSON))
        if _gdf_looks_valid(gdf):
            return gdf
    except Exception:
        pass
    try:
        download_official_districts()
        gdf = _normalize_official_gdf(gpd.read_file(OFFICIAL_GEOJSON))
        return gdf if _gdf_looks_valid(gdf) else None
    except Exception:
        return None


def build_district_polygons_from_crimes(crimes: pd.DataFrame) -> gpd.GeoDataFrame:
    """
    Fallback: convex hull dai punti crimine (meno preciso dei confini ufficiali).
    """
    work = filter_valid_coords(crimes)
    rows = []
    for dist, sub in work.groupby(config.COL_DISTRICT, observed=True):
        if len(sub) < 3:
            continue
        pts = MultiPoint(list(zip(sub[config.COL_LON], sub[config.COL_LAT])))
        geom = pts.convex_hull
        if geom.geom_type == "Point":
            geom = geom.buffer(0.005)
        if not _geometry_within_chicago(geom):
            continue
        rows.append({"district": int(dist), "geometry": geom})
    gdf = gpd.GeoDataFrame(rows, crs="EPSG:4326")
    gdf["district_label"] = gdf["district"].apply(lambda d: f"District {d}")
    DERIVED_GEOJSON.parent.mkdir(parents=True, exist_ok=True)
    gdf.to_file(DERIVED_GEOJSON, driver="GeoJSON")
    return gdf


@lru_cache(maxsize=2)
def get_district_boundaries(_parquet_mtime: float) -> gpd.GeoDataFrame:
    official = _load_official_geojson()
    if official is not None:
        return official
    if DERIVED_GEOJSON.exists():
        gdf = gpd.read_file(DERIVED_GEOJSON)
        gdf["district"] = pd.to_numeric(gdf["district"], errors="coerce").astype("Int64")
        return gdf.dropna(subset=["district"])
    raise FileNotFoundError("Poligoni distretto non ancora generati.")


def ensure_district_boundaries(crimes: pd.DataFrame) -> gpd.GeoDataFrame:
    official = _load_official_geojson()
    if official is not None:
        return official
    if DERIVED_GEOJSON.exists() and DERIVED_GEOJSON.stat().st_size > 1000:
        gdf = gpd.read_file(DERIVED_GEOJSON)
        gdf["district"] = pd.to_numeric(gdf["district"], errors="coerce")
        gdf = gdf.dropna(subset=["district"])
        if len(gdf) >= 5 and _gdf_looks_valid(gdf):
            return gdf
    return build_district_polygons_from_crimes(crimes)


def district_crime_stats(
    crimes: pd.DataFrame,
    time_slot: str | None = None,
) -> pd.DataFrame:
    df = crimes.copy()
    if time_slot:
        df = df[df[config.COL_TIME_SLOT].astype(str) == time_slot]
    stats = (
        df.groupby(config.COL_DISTRICT, observed=True)
        .size()
        .rename("n_crimes")
        .reset_index()
        .rename(columns={config.COL_DISTRICT: "district"})
    )
    stats["district"] = stats["district"].astype(int)
    stats["district_label"] = stats["district"].apply(lambda d: f"District {d}")
    return stats


def district_slot_matrix(crimes: pd.DataFrame) -> pd.DataFrame:
    mat = (
        crimes.groupby([config.COL_DISTRICT, config.COL_TIME_SLOT], observed=True)
        .size()
        .unstack(fill_value=0)
    )
    order = [s for s in config.TIME_SLOTS if s in mat.columns]
    return mat.reindex(columns=order)


def beat_to_district_map(crimes: pd.DataFrame) -> pd.Series:
    return (
        crimes.dropna(subset=[config.COL_BEAT, config.COL_DISTRICT])
        .groupby(config.COL_BEAT)[config.COL_DISTRICT]
        .agg(lambda s: int(s.mode().iloc[0]))
    )


def aggregate_risk_by_district(
    risk_agg: pd.DataFrame,
    crimes: pd.DataFrame,
) -> pd.DataFrame:
    """Aggrega rischio Beat×fascia → District (somma risk_score)."""
    b2d = beat_to_district_map(crimes).rename("district")
    tmp = risk_agg.copy()
    tmp["beat"] = pd.to_numeric(tmp["zone"], errors="coerce")
    tmp = tmp.merge(b2d, left_on="beat", right_index=True, how="left")
    tmp = tmp.dropna(subset=["district"])
    out = (
        tmp.groupby("district", observed=True)
        .agg(
            risk_score=("risk_score", "sum"),
            risk_mean=("risk_score", "mean"),
            n_cells=("risk_score", "size"),
        )
        .reset_index()
    )
    out["district"] = out["district"].astype(int)
    rmax = float(out["risk_score"].max()) or 1.0
    out["risk_index"] = 100 * out["risk_score"] / rmax
    out["district_label"] = out["district"].apply(lambda d: f"District {d}")
    return out.sort_values("risk_score", ascending=False)


def add_safety_scores(stats: pd.DataFrame, value_col: str = "n_crimes") -> pd.DataFrame:
    """Aggiunge rischio relativo (0–100) e indici di sicurezza per la UI consumer."""
    out = stats.copy()
    vmax = float(out[value_col].max()) if len(out) else 0.0
    if vmax <= 0:
        out["risk_index"] = 0.0
    else:
        out["risk_index"] = 100.0 * out[value_col] / vmax
    out["safety_score"] = 100.0 - out["risk_index"]
    out["livello"] = pd.cut(
        out["risk_index"],
        bins=[-0.1, 33, 66, 100],
        labels=["Più tranquilla", "Attenzione", "Più segnalazioni"],
    )
    return out


def make_district_choropleth(
    gdf: gpd.GeoDataFrame,
    stats: pd.DataFrame,
    value_col: str,
    title: str = "",
    color_scale: str = "YlOrRd",
    hover_cols: list[str] | None = None,
    colorbar_title: str | None = None,
    height: int = 640,
) -> px.choropleth_mapbox:
    merged = gdf.merge(stats, on="district", how="left", suffixes=("", "_stat"))
    if value_col not in merged.columns:
        raise KeyError(f"Colonna '{value_col}' assente nelle statistiche distretto.")
    merged[value_col] = merged[value_col].fillna(0)

    if "district_label_stat" in merged.columns:
        merged["district_label"] = merged["district_label_stat"].fillna(
            merged["district_label"]
        )
        merged = merged.drop(columns=["district_label_stat"])

    geojson = json.loads(merged.to_json())
    bar_title = colorbar_title or value_col.replace("_", " ").title()

    fig = px.choropleth_mapbox(
        merged,
        geojson=geojson,
        locations="district",
        featureidkey="properties.district",
        color=value_col,
        hover_name="district_label",
        hover_data=hover_cols or [value_col],
        color_continuous_scale=color_scale,
        mapbox_style="carto-positron",
        center={"lat": 41.84, "lon": -87.68},
        zoom=9.35,
        opacity=0.82,
        title=title or None,
        labels={value_col: bar_title},
    )
    fig.update_layout(
        margin=dict(l=0, r=0, t=8 if not title else 40, b=0),
        height=height,
        paper_bgcolor="rgba(0,0,0,0)",
        plot_bgcolor="rgba(0,0,0,0)",
        font=dict(family="DM Sans, Helvetica Neue, sans-serif", color="#1c2430", size=13),
        coloraxis_colorbar=dict(
            title=bar_title,
            thickness=12,
            len=0.55,
            y=0.45,
            bgcolor="rgba(255,255,255,0.75)",
        ),
    )
    fig.update_traces(marker_line_width=1.4, marker_line_color="#ffffff")
    return fig
