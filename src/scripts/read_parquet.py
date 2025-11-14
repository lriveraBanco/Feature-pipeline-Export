#!/usr/bin/env python3
"""Herramienta simple para inspeccionar y exportar un Parquet generado por el
feature-pipeline.

Uso:
  python src\scripts\read_parquet.py [--path PATH] [--head N] [--schema] [--cols c1,c2] [--to-csv out.csv]

Ejemplos (PowerShell):
  python src\scripts\read_parquet.py
  python src\scripts\read_parquet.py --path feature_pipeline_output\features.parquet --head 20
  python src\scripts\read_parquet.py --schema
  python src\scripts\read_parquet.py --cols fecha_hora,api_name,familia --to-csv sample.csv
"""
from __future__ import annotations

import argparse
import sys
from pathlib import Path
from typing import Optional

try:
    import pyarrow.parquet as pq
except Exception:
    pq = None

import pandas as pd


def show_schema_with_pyarrow(path: Path):
    if pq is None:
        print('pyarrow no disponible: se omite el esquema por pyarrow')
        return
    pf = pq.ParquetFile(str(path))
    print('Num row groups:', pf.num_row_groups)
    print('Schema:')
    print(pf.schema)


def main(argv: Optional[list[str]] = None):
    p = argparse.ArgumentParser(description='Inspeccionar un Parquet de features')
    p.add_argument('--path', '-p', default='feature_pipeline_output/features.parquet', help='Ruta al parquet')
    p.add_argument('--head', type=int, default=10, help='Número de filas a mostrar (head)')
    p.add_argument('--schema', action='store_true', help='Mostrar esquema/metadata (pyarrow si está disponible)')
    p.add_argument('--cols', type=str, default=None, help='Lista separada por comas de columnas a leer (más rápido)')
    p.add_argument('--to-csv', type=str, default=None, help='Exportar una muestra a CSV')

    args = p.parse_args(argv)
    path = Path(args.path)
    if not path.exists():
        print(f'ERROR: archivo no encontrado: {path}', file=sys.stderr)
        sys.exit(2)

    # print basic info
    print('Leyendo parquet ->', path)
    if args.schema:
        show_schema_with_pyarrow(path)

    cols = None
    if args.cols:
        cols = [c.strip() for c in args.cols.split(',') if c.strip()]

    # read with pandas (can accept columns=)
    try:
        if cols:
            df = pd.read_parquet(path, columns=cols)
        else:
            df = pd.read_parquet(path)
    except Exception as e:
        print('Error leyendo parquet con pandas:', e, file=sys.stderr)
        # if pyarrow available, try a schema-only inspect
        if pq is not None:
            print('\nIntentando mostrar metadata con pyarrow...')
            try:
                show_schema_with_pyarrow(path)
            except Exception as e2:
                print('pyarrow también falló:', e2, file=sys.stderr)
        sys.exit(3)

    print('\nShape:', df.shape)
    print('\nColumns:')
    print(list(df.columns))
    print('\nDtypes:')
    print(df.dtypes)
    print(f"\nHead ({args.head}):")
    print(df.head(args.head).to_string(index=False))

    # export sample
    if args.to_csv:
        sample = df.head(args.head) if args.head else df
        out = Path(args.to_csv)
        out.parent.mkdir(parents=True, exist_ok=True)
        sample.to_csv(out, index=False)
        print(f'Exportado sample a CSV: {out}')


if __name__ == '__main__':
    main()
