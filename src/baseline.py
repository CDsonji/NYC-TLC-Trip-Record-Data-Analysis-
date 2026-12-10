from sklearn.base import BaseEstimator, RegressorMixin
from sklearn.linear_model import Ridge
from sklearn.metrics import mean_absolute_error, root_mean_squared_error, r2_score
import pandas as pd
import numpy as np

class ZoneMeanBaseline(BaseEstimator, RegressorMixin):
    """Predicts each zone's historical training mean hourly demand."""

    def __init__(self, zone_col: str = "PULocationID"):
        self.zone_col = zone_col

    def fit(self, X: pd.DataFrame, y: pd.Series):
        df_tmp = pd.DataFrame({self.zone_col: X[self.zone_col].values, "y": np.asarray(y)})
        self.global_mean_ = float(df_tmp["y"].mean())
        self.zone_means_ = df_tmp.groupby(self.zone_col)["y"].mean().to_dict()
        return self

    def predict(self, X: pd.DataFrame) -> np.ndarray:
        preds = X[self.zone_col].map(self.zone_means_).fillna(self.global_mean_).to_numpy(dtype=float)
        return np.clip(preds, 0.0, None)


class SeasonalProfileBaseline(BaseEstimator, RegressorMixin):
    """Predicts historical training mean conditioned on (Zone, Hour-of-Day, Day-of-Week)."""

    def __init__(self, zone_col: str = "PULocationID", hour_col: str = "hour", dow_col: str = "dayofweek"):
        self.zone_col = zone_col
        self.hour_col = hour_col
        self.dow_col = dow_col

    def fit(self, X: pd.DataFrame, y: pd.Series):
        df_tmp = pd.DataFrame({
            self.zone_col: X[self.zone_col].values,
            self.hour_col: X[self.hour_col].values,
            self.dow_col: X[self.dow_col].values,
            "y": np.asarray(y),
        })
        self.global_mean_ = float(df_tmp["y"].mean())
        self.zone_means_ = df_tmp.groupby(self.zone_col)["y"].mean()
        self.profile_means_ = (
            df_tmp.groupby([self.zone_col, self.hour_col, self.dow_col])["y"]
            .mean()
            .rename("pred")
            .reset_index()
        )
        return self

    def predict(self, X: pd.DataFrame) -> np.ndarray:
        keys = X[[self.zone_col, self.hour_col, self.dow_col]].copy()
        merged = keys.merge(
            self.profile_means_,
            on=[self.zone_col, self.hour_col, self.dow_col],
            how="left",
        )
        fallback = keys[self.zone_col].map(self.zone_means_).fillna(self.global_mean_)
        preds = merged["pred"].fillna(fallback).to_numpy(dtype=float)
        return np.clip(preds, 0.0, None)