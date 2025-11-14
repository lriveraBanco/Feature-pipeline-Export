"""Training helpers: train and save model."""
from pathlib import Path
import joblib
from typing import Any

def train_model(estimator: Any, X_train, y_train, output_dir: str, model_name: str = 'model.joblib') -> Path:
    """Train estimator and save to output_dir/model_name. Returns path."""
    estimator.fit(X_train, y_train)
    out = Path(output_dir)
    out.mkdir(parents=True, exist_ok=True)
    model_path = out.joinpath(model_name)
    joblib.dump(estimator, model_path)
    return model_path
