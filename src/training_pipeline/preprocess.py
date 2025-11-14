"""Preprocessing helpers for the training pipeline.

Functions here load the features parquet produced by the feature-pipeline and
prepare X, y for model training. This is intentionally simple and easy to
extend for your MLOps lifecycle.
"""
from pathlib import Path
import pandas as pd
import numpy as np
from typing import Tuple, List


def load_features(parquet_path: str, use_cols: List[str] | None = None) -> pd.DataFrame:
    """Load the features parquet and return a DataFrame.

    parquet_path: path to features.parquet
    use_cols: optional list of columns to read (faster)
    """
    p = Path(parquet_path)
    if not p.exists():
        raise FileNotFoundError(f"Parquet no encontrado: {p}")
    if use_cols:
        df = pd.read_parquet(p, columns=use_cols)
    else:
        df = pd.read_parquet(p)
    return df


def prepare_xy(df: pd.DataFrame, target: str = 'llamados', drop_cols: List[str] | None = None,
               shift_target: int = -1) -> Tuple[pd.DataFrame, pd.Series]:
    """Prepare X, y from features DataFrame.

    By default the target is the next-period value of `llamados` (shift -1).
    shift_target: -1 means predict next period; 0 means same period.
    drop_cols: list of columns to drop from X (identifiers, timestamps, target).
    Returns (X, y) with aligned indices.
    """
    df = df.copy()
    if target not in df.columns:
        raise ValueError(f"Target '{target}' not found in DataFrame columns")

    # build y by shifting target series (default next-period prediction)
    y = df[target].shift(shift_target)

    # default drop columns
    default_drop = ['fecha_hora', 'api_name', 'familia', 'imputed_flag']
    if drop_cols:
        default_drop.extend(drop_cols)

    X = df.drop(columns=[c for c in default_drop if c in df.columns] + [target], errors='ignore')

    # drop rows where y is nan
    mask = ~y.isna()
    X = X.loc[mask].reset_index(drop=True)
    y = y.loc[mask].reset_index(drop=True)

    # ensure numeric columns only for X (simple strategy)
    X_numeric = X.select_dtypes(include=[np.number]).fillna(0)
    return X_numeric, y
