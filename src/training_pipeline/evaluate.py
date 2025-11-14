"""Evaluation helpers for the training pipeline."""
from typing import Any
import numpy as np
from sklearn.metrics import mean_absolute_error, mean_squared_error


def evaluate_regression(y_true, y_pred) -> dict:
    """Compute basic regression metrics."""
    mae = mean_absolute_error(y_true, y_pred)
    rmse = mean_squared_error(y_true, y_pred, squared=False)
    return {"mae": float(mae), "rmse": float(rmse)}
