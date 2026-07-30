"""Modello XGBoost: training e previsioni future zona × fascia."""

from __future__ import annotations

import sys
from pathlib import Path

import joblib
import numpy as np
import pandas as pd
from xgboost import XGBRegressor

TESI_ROOT = Path(__file__).resolve().parents[2]
if str(TESI_ROOT) not in sys.path:
    sys.path.insert(0, str(TESI_ROOT))

import config
from src.models.dataset import (
    _attach_encodings_and_means,
    build_panel,
    matrix_xy,
)

from services.paths import MODEL_PATH, RISK_CSV


def _period_key_single(dt: pd.Timestamp, grain: str = "week") -> pd.Timestamp:
    s = pd.Series([dt])
    if grain == "week":
        return s.dt.to_period("W-SUN").dt.start_time.iloc[0]
    if grain == "month":
        return s.dt.to_period("M").dt.start_time.iloc[0]
    return s.dt.normalize().iloc[0]


def _future_periods(last_period: pd.Timestamp, n: int, grain: str = "week") -> list[pd.Timestamp]:
    periods: list[pd.Timestamp] = []
    cur = pd.Timestamp(last_period)
    for _ in range(n):
        if grain == "week":
            cur = cur + pd.Timedelta(weeks=1)
        elif grain == "month":
            cur = (cur + pd.offsets.MonthBegin(1)).normalize()
        else:
            cur = cur + pd.Timedelta(days=1)
        periods.append(_period_key_single(cur, grain))
    return periods


def build_future_features(crimes: pd.DataFrame, n_weeks: int = 1) -> pd.DataFrame:
    """Pannello future (zone × slot × periodo) con feature pronte per XGBoost."""
    grain = config.MODEL_GRAIN
    panel = build_panel(crimes, grain=grain)
    last_period = sorted(panel["period"].unique())[-1]
    future_ps = _future_periods(last_period, n_weeks, grain)

    zones = sorted(panel["zone"].unique())
    slots = list(config.TIME_SLOTS.keys())
    rows = []
    for p in future_ps:
        pdt = pd.Timestamp(p)
        for z in zones:
            for slot in slots:
                rows.append(
                    {
                        "zone": z,
                        "period": p,
                        config.COL_TIME_SLOT: slot,
                        config.TARGET_COL: 0,
                        "dow": int(pdt.dayofweek),
                        "month": int(pdt.month),
                        "weekofyear": int(pdt.isocalendar().week),
                        "year": int(pdt.year),
                    }
                )
    future_df = pd.DataFrame(rows)

    hist = panel.sort_values(["zone", config.COL_TIME_SLOT, "period"])
    stats = (
        hist.groupby(["zone", config.COL_TIME_SLOT], observed=True)[config.TARGET_COL]
        .agg(last="last", roll4=lambda s: float(s.tail(4).mean()))
        .reset_index()
    )
    future_df = future_df.merge(stats, on=["zone", config.COL_TIME_SLOT], how="left")
    future_df["lag_1"] = future_df["last"].fillna(0)
    future_df["roll_mean_4"] = future_df["roll4"].fillna(0)
    future_df = future_df.drop(columns=["last", "roll4"])

    _, future_df, _ = _attach_encodings_and_means(panel, future_df)
    return future_df


class RiskPredictor:
    def __init__(self) -> None:
        self.model: XGBRegressor | None = None
        self.is_fitted = False

    def load_saved(self) -> bool:
        if not MODEL_PATH.exists():
            return False
        payload = joblib.load(MODEL_PATH)
        wrapper = payload.get("model")
        if wrapper is not None and hasattr(wrapper, "model"):
            self.model = wrapper.model
            self.is_fitted = True
            return True
        return False

    def fit_full(self, crimes: pd.DataFrame) -> "RiskPredictor":
        panel = build_panel(crimes, grain=config.MODEL_GRAIN)
        dummy = panel.head(1).copy()
        train, _, _ = _attach_encodings_and_means(panel, dummy)
        X, y = matrix_xy(train)
        self.model = XGBRegressor(**config.XGB_PARAMS_CV)
        self.model.fit(X, y)
        self.is_fitted = True
        return self

    def ensure_ready(self, crimes: pd.DataFrame, retrain: bool = False) -> None:
        if retrain or not self.is_fitted:
            self.fit_full(crimes)
        elif self.model is None:
            if not self.load_saved():
                self.fit_full(crimes)

    def predict_future(self, crimes: pd.DataFrame, n_weeks: int = 1) -> pd.DataFrame:
        self.ensure_ready(crimes)
        future_df = build_future_features(crimes, n_weeks=n_weeks)
        X, _ = matrix_xy(future_df)
        y_pred = np.clip(self.model.predict(X), 0, None)

        out = future_df[["zone", "period", config.COL_TIME_SLOT]].copy()
        out["risk_score"] = y_pred
        rmax = float(out["risk_score"].max()) or 1.0
        out["risk_index"] = 100 * out["risk_score"] / rmax
        out["rank_in_period"] = (
            out.groupby("period")["risk_score"].rank(ascending=False, method="min").astype(int)
        )
        return out.sort_values(["period", "risk_score"], ascending=[True, False])

    @staticmethod
    def aggregate_risk(pred: pd.DataFrame) -> pd.DataFrame:
        agg = (
            pred.groupby(["zone", config.COL_TIME_SLOT], observed=True)
            .agg(
                risk_score=("risk_score", "mean"),
                risk_max=("risk_score", "max"),
                n_periods=("period", "nunique"),
            )
            .reset_index()
            .sort_values("risk_score", ascending=False)
        )
        rmax = float(agg["risk_score"].max()) or 1.0
        agg["risk_index"] = 100 * agg["risk_score"] / rmax
        agg.insert(0, "rank", range(1, len(agg) + 1))
        return agg


def load_precomputed_risk() -> pd.DataFrame | None:
    if RISK_CSV.exists():
        df = pd.read_csv(RISK_CSV)
        if "risk_index_0_100" in df.columns and "risk_index" not in df.columns:
            df = df.rename(columns={"risk_index_0_100": "risk_index"})
        return df
    return None
