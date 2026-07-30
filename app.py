"""
Chicago Zone — strumento semplice per capire dove e quando le zone sono più tranquille.
"""

from __future__ import annotations

import sys
from pathlib import Path

import geopandas as gpd
import pandas as pd
import streamlit as st

APP_ROOT = Path(__file__).resolve().parent
if str(APP_ROOT) not in sys.path:
    sys.path.insert(0, str(APP_ROOT))

import config
from services.data import filter_crimes, load_crimes_df
from services.paths import PARQUET_PATH

# Tipologie più rilevanti per un utilizzo quotidiano
CRIME_CHOICES = {
    "Tutti i tipi": None,
    "Furti": "THEFT",
    "Batterie / aggressioni": "BATTERY",
    "Danni criminali": "CRIMINAL DAMAGE",
    "Assalti": "ASSAULT",
    "Furti d'auto": "MOTOR VEHICLE THEFT",
    "Rapine": "ROBBERY",
    "Scassi": "BURGLARY",
}

SLOT_LABELS = {
    "Tutto il giorno": None,
    "Notte (00–05)": "00-05 Notte",
    "Mattina (06–09)": "06-09 Mattina",
    "Mattina / pranzo (10–13)": "10-13 Mattina/Pranzo",
    "Pomeriggio (14–17)": "14-17 Pomeriggio",
    "Sera (18–21)": "18-21 Sera",
    "Tarda sera (22–23)": "22-23 Notte precoce",
}

POLYGON_CACHE_VERSION = 3

st.set_page_config(
    page_title="Chicago Zone",
    page_icon="📍",
    layout="wide",
    initial_sidebar_state="collapsed",
)


def inject_style() -> None:
    st.markdown(
        """
<style>
@import url('https://fonts.googleapis.com/css2?family=DM+Sans:wght@400;500;600;700&family=Fraunces:opsz,wght@9..144,500;9..144,700&display=swap');

html, body, [class*="css"] {
  font-family: "DM Sans", "Helvetica Neue", sans-serif;
}

.stApp {
  background:
    radial-gradient(1200px 600px at 12% -10%, #d9ebe3 0%, transparent 55%),
    radial-gradient(900px 500px at 100% 0%, #e8eef5 0%, transparent 50%),
    linear-gradient(180deg, #f4f7f5 0%, #eef2f0 100%);
}

header[data-testid="stHeader"] { background: transparent; }
#MainMenu, footer { visibility: hidden; }

.block-container {
  padding-top: 1.2rem !important;
  padding-bottom: 2rem !important;
  max-width: 1280px;
}

.cz-brand {
  font-family: "Fraunces", Georgia, serif;
  font-size: clamp(2rem, 4vw, 2.75rem);
  font-weight: 700;
  letter-spacing: -0.03em;
  color: #15352c;
  line-height: 1.05;
  margin: 0;
}

.cz-sub {
  margin: 0.45rem 0 0;
  color: #4a5a54;
  font-size: 1.05rem;
  max-width: 38rem;
  line-height: 1.45;
}

.cz-legend {
  display: flex;
  gap: 1rem;
  flex-wrap: wrap;
  align-items: center;
  margin: 0.75rem 0 0.25rem;
  color: #3d4a45;
  font-size: 0.92rem;
}

.cz-dot {
  display: inline-block;
  width: 0.7rem;
  height: 0.7rem;
  border-radius: 999px;
  margin-right: 0.35rem;
  vertical-align: middle;
}

.cz-panel {
  background: rgba(255,255,255,0.72);
  border: 1px solid rgba(21, 53, 44, 0.08);
  border-radius: 18px;
  padding: 1rem 1.05rem 0.85rem;
  backdrop-filter: blur(8px);
}

.cz-panel h3 {
  font-family: "Fraunces", Georgia, serif;
  font-size: 1.05rem;
  margin: 0 0 0.65rem;
  color: #15352c;
}

.cz-row {
  display: flex;
  justify-content: space-between;
  gap: 0.75rem;
  padding: 0.55rem 0;
  border-bottom: 1px solid rgba(21, 53, 44, 0.07);
  font-size: 0.95rem;
}

.cz-row:last-child { border-bottom: none; }
.cz-row strong { color: #15352c; }
.cz-muted { color: #66756e; font-size: 0.85rem; }
.cz-badge {
  font-size: 0.78rem;
  font-weight: 600;
  padding: 0.18rem 0.5rem;
  border-radius: 999px;
  white-space: nowrap;
}
.cz-safe { background: #d9f0e3; color: #1b5c3d; }
.cz-mid { background: #f5ebcf; color: #7a5a12; }
.cz-hot { background: #f6d9d5; color: #8a2f28; }

div[data-testid="stSelectbox"] label {
  font-weight: 600 !important;
  color: #15352c !important;
}

[data-testid="stExpander"] {
  background: rgba(255,255,255,0.55);
  border-radius: 14px;
  border: 1px solid rgba(21, 53, 44, 0.08);
}
</style>
        """,
        unsafe_allow_html=True,
    )


@st.cache_data(show_spinner="Caricamento dati…")
def get_crimes() -> pd.DataFrame:
    if not PARQUET_PATH.exists():
        raise FileNotFoundError(
            f"Dataset non trovato: {PARQUET_PATH}\n"
            "Esegui prima: python main.py --phase prepare"
        )
    return load_crimes_df()


@st.cache_data(show_spinner="Preparazione mappa…")
def get_district_gdf(_mtime: float, _poly_version: int, crimes: pd.DataFrame) -> gpd.GeoDataFrame:
    from services.district_map import ensure_district_boundaries

    return ensure_district_boundaries(crimes)


def badge_class(livello: str) -> str:
    if livello == "Più tranquilla":
        return "cz-safe"
    if livello == "Attenzione":
        return "cz-mid"
    return "cz-hot"


def render_rank_list(title: str, rows: pd.DataFrame) -> None:
    items = []
    for _, r in rows.iterrows():
        livello = str(r["livello"])
        items.append(
            f"""<div class="cz-row">
              <div>
                <strong>Distretto {int(r['district'])}</strong>
                <div class="cz-muted">{int(r['n_crimes']):,} segnalazioni</div>
              </div>
              <span class="cz-badge {badge_class(livello)}">{livello}</span>
            </div>"""
        )
    st.markdown(
        f"""<div class="cz-panel"><h3>{title}</h3>{''.join(items)}</div>""",
        unsafe_allow_html=True,
    )


def page_map(df_full: pd.DataFrame) -> None:
    from services.district_map import (
        add_safety_scores,
        district_crime_stats,
        make_district_choropleth,
    )

    st.markdown(
        """
        <p class="cz-brand">Chicago Zone</p>
        <p class="cz-sub">
          Scegli fascia oraria e tipo di crimine: la mappa ti mostra subito
          quali distretti risultano più tranquilli e quali hanno più segnalazioni.
        </p>
        """,
        unsafe_allow_html=True,
    )

    controls = st.columns([1.15, 1.15, 0.9])
    with controls[0]:
        slot_ui = st.selectbox("Quando?", list(SLOT_LABELS.keys()), index=0)
    with controls[1]:
        crime_ui = st.selectbox("Che cosa ti interessa?", list(CRIME_CHOICES.keys()), index=0)
    with controls[2]:
        years = sorted(df_full[config.COL_YEAR].dropna().unique().astype(int))
        year_from = years[-3] if len(years) >= 3 else years[0]
        year_sel = st.select_slider(
            "Periodo",
            options=years,
            value=(year_from, years[-1]),
            help="Anni considerati nella mappa",
        )

    slot_val = SLOT_LABELS[slot_ui]
    crime_code = CRIME_CHOICES[crime_ui]
    y0, y1 = year_sel if isinstance(year_sel, tuple) else (year_sel, year_sel)

    df = filter_crimes(
        df_full,
        date_from=pd.Timestamp(f"{y0}-01-01"),
        date_to=pd.Timestamp(f"{y1}-12-31 23:59:59"),
        primary_types=[crime_code] if crime_code else None,
    )
    if slot_val is not None:
        df = df[df[config.COL_TIME_SLOT].astype(str) == slot_val]

    dstats = district_crime_stats(df, time_slot=None)
    all_dist = (
        df_full[config.COL_DISTRICT]
        .dropna()
        .astype(int)
        .drop_duplicates()
        .sort_values()
    )
    dstats = (
        pd.DataFrame({"district": all_dist})
        .merge(dstats, on="district", how="left")
        .fillna({"n_crimes": 0})
    )
    dstats["district_label"] = dstats["district"].apply(lambda d: f"District {int(d)}")
    dstats = add_safety_scores(dstats)

    st.markdown(
        """
        <div class="cz-legend">
          <span><span class="cz-dot" style="background:#2f9e6b"></span>Più tranquilla</span>
          <span><span class="cz-dot" style="background:#e0b34d"></span>Attenzione</span>
          <span><span class="cz-dot" style="background:#c4473a"></span>Più segnalazioni</span>
        </div>
        """,
        unsafe_allow_html=True,
    )

    map_col, side_col = st.columns([2.35, 1], gap="large")

    with map_col:
        mtime = PARQUET_PATH.stat().st_mtime if PARQUET_PATH.exists() else 0.0
        gdf = get_district_gdf(mtime, POLYGON_CACHE_VERSION, df_full)
        fig = make_district_choropleth(
            gdf,
            dstats,
            value_col="risk_index",
            title="",
            color_scale=["#2f9e6b", "#d8c56a", "#c4473a"],
            hover_cols={"n_crimes": True, "risk_index": ":.0f", "livello": True},
            colorbar_title="Rischio",
            height=680,
        )
        st.plotly_chart(fig, use_container_width=True, config={"displayModeBar": False})
        st.caption(
            f"{len(df):,} eventi · {crime_ui.lower()} · {slot_ui.lower()} · anni {y0}–{y1}"
        )

    with side_col:
        safer = dstats.sort_values("risk_index", ascending=True).head(5)
        riskier = dstats.sort_values("risk_index", ascending=False).head(5)
        render_rank_list("Zone più tranquille", safer)
        st.write("")
        render_rank_list("Zone con più segnalazioni", riskier)
        st.markdown(
            '<p class="cz-muted" style="margin-top:0.85rem">'
            "Il confronto è relativo alla selezione attuale: "
            "verde = meno eventi, rosso = più eventi tra i distretti di Chicago."
            "</p>",
            unsafe_allow_html=True,
        )


def page_advanced(df_full: pd.DataFrame) -> None:
    """Sezione opzionale per chi vuole la previsione del modello."""
    from services.district_map import (
        add_safety_scores,
        aggregate_risk_by_district,
        make_district_choropleth,
    )
    from services.model import RiskPredictor, load_precomputed_risk

    st.markdown("### Previsione prossime settimane")
    st.caption("Usa il modello XGBoost validato nella tesi. Opzionale: non serve per l’uso quotidiano.")

    use_pre = st.checkbox("Usa ranking già calcolato (più veloce)", value=True)
    if st.button("Mostra previsione", type="primary"):
        with st.spinner("Calcolo in corso…"):
            if use_pre:
                risk_agg = load_precomputed_risk()
                if risk_agg is None:
                    st.error("File di rischio non trovato. Esegui `python main.py --phase results`.")
                    return
            else:
                mtime = PARQUET_PATH.stat().st_mtime if PARQUET_PATH.exists() else 0.0

                @st.cache_resource(show_spinner="Caricamento modello…")
                def _pred(_m: float) -> RiskPredictor:
                    p = RiskPredictor()
                    p.load_saved()
                    if not p.is_fitted:
                        p.fit_full(get_crimes())
                    return p

                pred = _pred(mtime)
                detail = pred.predict_future(get_crimes(), n_weeks=1)
                risk_agg = RiskPredictor.aggregate_risk(detail)
            st.session_state["risk_agg"] = risk_agg

    if "risk_agg" not in st.session_state:
        return

    risk_agg = st.session_state["risk_agg"]
    dist_risk = add_safety_scores(
        aggregate_risk_by_district(risk_agg, df_full).rename(columns={"risk_score": "n_crimes"}),
        value_col="n_crimes",
    )
    mtime = PARQUET_PATH.stat().st_mtime if PARQUET_PATH.exists() else 0.0
    gdf = get_district_gdf(mtime, POLYGON_CACHE_VERSION, df_full)
    fig = make_district_choropleth(
        gdf,
        dist_risk,
        value_col="risk_index",
        color_scale=["#2f9e6b", "#d8c56a", "#c4473a"],
        hover_cols={"n_crimes": True, "risk_index": ":.0f"},
        colorbar_title="Rischio previsto",
        height=520,
    )
    st.plotly_chart(fig, use_container_width=True, config={"displayModeBar": False})


def main() -> None:
    inject_style()

    try:
        df_raw = get_crimes()
    except FileNotFoundError as e:
        st.error(str(e))
        st.stop()

    page_map(df_raw)

    with st.expander("Previsione avanzata (modello)"):
        page_advanced(df_raw)


if __name__ == "__main__":
    main()
