"""Minimal orchestrator for training pipeline.

Usage:
    python -m training_pipeline.pipeline --features path/to/features.parquet --output feature_pipeline_output/train

This script is intentionally minimal: it loads features, prepares X/y (next-period
prediction by default), splits train/test, fits a sklearn RandomForestRegressor
if available, saves model and prints evaluation.
"""
import argparse
from pathlib import Path
import importlib
import sys

from training_pipeline.preprocess import load_features, prepare_xy


def _local_flow(args):
    """Fallback local training flow (kept minimal).

    This runs only if `training-pipeline-bc` is not available. It mimics the
    simple behavior: load features, prepare X/y, train a small model if
    scikit-learn is available.
    """
    import pandas as pd
    from training_pipeline.train import train_model
    from training_pipeline.evaluate import evaluate_regression

    df = load_features(args.features)
    X, y = prepare_xy(df)

    # simple split
    split_idx = int(len(X) * (1 - args.test_size))
    X_train, X_test = X.iloc[:split_idx], X.iloc[split_idx:]
    y_train, y_test = y.iloc[:split_idx], y.iloc[split_idx:]

    # try to import sklearn estimator
    try:
        from sklearn.ensemble import RandomForestRegressor
    except Exception as e:
        raise RuntimeError('scikit-learn is required to run local training. Install with: python -m pip install scikit-learn') from e

    est = RandomForestRegressor(n_estimators=50, random_state=42)
    model_path = train_model(est, X_train, y_train, args.output)

    # predict and evaluate
    y_pred = est.predict(X_test)
    metrics = evaluate_regression(y_test, y_pred)

    print('Model saved to:', model_path)
    print('Evaluation:', metrics)


def main(argv=None):
    p = argparse.ArgumentParser(description='Training pipeline orchestrator')
    p.add_argument('--features', '-f', default='feature_pipeline_output/features.parquet', help='Parquet de features')
    p.add_argument('--output', '-o', default='feature_pipeline_output/train', help='Directorio de salida para modelos y artefactos')
    p.add_argument('--test-size', type=float, default=0.2, help='Fraction for test split')
    args = p.parse_args(argv)

    # Prefer using external library `training-pipeline-bc` when available.
    try:
        tp = importlib.import_module('training_pipeline_bc')
        print('Using external training-pipeline-bc library')

        # Try common entrypoints based on library conventions.
        # 1) run(features, output, **kwargs)
        if hasattr(tp, 'run') and callable(tp.run):
            tp.run(args.features, args.output, test_size=args.test_size)
            return

        # 2) train_from_features(features, output, **kwargs)
        if hasattr(tp, 'train_from_features') and callable(tp.train_from_features):
            tp.train_from_features(args.features, args.output, test_size=args.test_size)
            return

        # 3) Pipeline class with .run or .fit
        if hasattr(tp, 'Pipeline'):
            try:
                P = getattr(tp, 'Pipeline')
                inst = P()
                if hasattr(inst, 'run') and callable(inst.run):
                    inst.run(features=args.features, output=args.output, test_size=args.test_size)
                    return
                if hasattr(inst, 'fit') and callable(inst.fit):
                    # attempt to call fit with minimal args
                    inst.fit(args.features, output=args.output)
                    return
            except Exception:
                # fallthrough to local
                pass

        # If we reached here, the external package is present but no known API
        print('training-pipeline-bc installed but no supported entrypoint found; falling back to local flow', file=sys.stderr)
    except ImportError:
        print('training-pipeline-bc not installed; using local training flow')

    # fallback local implementation
    _local_flow(args)


if __name__ == '__main__':
    main()
