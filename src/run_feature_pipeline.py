"""Small runner to execute the feature pipeline using a config YAML.

Usage (PowerShell):
    python run_feature_pipeline.py [optional/path/to/config.yaml]

This script imports `pipeline.py` by file path to avoid issues with the
hyphenated package directory name. It calls `build_and_save_features(config)`
which will create a parquet file with extracted features.
"""
import sys
import os
import importlib.util

DEFAULT_PIPELINE_PATH = os.path.join(os.path.dirname(__file__), "vapi-modelo-predictivo-apis-dev", "pipeline.py")


def import_pipeline_module(path: str):
    spec = importlib.util.spec_from_file_location("pipeline", path)
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


def main():
    from pathlib import Path
    # default config inside package
    default_config = os.path.join(os.path.dirname(__file__), "vapi-modelo-predictivo-apis-dev", "config.yaml")
    config_path = sys.argv[1] if len(sys.argv) > 1 else default_config
    config_path = str(Path(config_path).resolve())

    if not os.path.exists(config_path):
        print(f"Config file not found: {config_path}")
        sys.exit(2)

    pipeline = import_pipeline_module(DEFAULT_PIPELINE_PATH)
    pipeline.build_and_save_features(config_path)


if __name__ == "__main__":
    main()
