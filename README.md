# vapi-modelo-predictivo-apis-dev

Este repositorio contiene la implementación del pipeline de extracción y
construcción de features utilizado por los modelos predictivos de demanda de
APIs. A continuación encontrarás instrucciones detalladas en español para
preparar el entorno, ejecutar el pipeline, comprender las features generadas y
resolver problemas comunes.

## Resumen rápido
- Código principal del feature-pipeline: `src/vapi-modelo-predictivo-apis-dev/pipeline.py`
- Runner conveniente: `src/run_feature_pipeline.py` (usa `config.yaml` dentro del paquete por defecto)
- Entrada: datos históricos (CSV/XLS/XLSX) con esquema esperado (ver sección `Formato de datos`)
- Salida: `feature_pipeline_output/features.parquet` y `feature_pipeline_output/manifest.yaml`

## Requisitos
- Python 3.8 o superior (probado con 3.9+) 
- Se recomienda crear un entorno virtual (venv) y usar PowerShell en Windows
- Dependencias: `src/requirements.txt` (y opcionalmente `src/requirements-private.txt` si existen paquetes privados)

### Crear y activar venv (PowerShell)
```powershell
python -m venv .venv
.\.venv\Scripts\Activate.ps1
python -m pip install --upgrade pip setuptools wheel
pip install -r src\requirements.txt
```

Si tu organización usa un índice privado (Artifactory), puede ser necesario
usar la opción `-i` al instalar o configurar un `pip.conf`/`pip.ini` con las
credenciales apropiadas.

## Formato esperado de los datos de entrada
El pipeline espera ficheros CSV o Excel con al menos las columnas siguientes
o bien un índice datetime:

- `api_name` (string)
- `familia` (string)
- `anio`, `mes`, `dia`, `hora` (opcional: si están presentes se construye `fecha_hora`)
- `llamados` (numérico: número de llamados por periodo)

Si los archivos ya tienen un índice datetime se usa ese índice. Si no, el
pipeline intentará crear `fecha_hora` a partir de `anio/mes/dia/hora`.

## Configuración
El pipeline usa `src/vapi-modelo-predictivo-apis-dev/config.yaml` por defecto.
Parámetros importantes en el YAML:

- `historic_path`: ruta a ficheros históricos (puede ser directorio o archivo)
- `output_dir`: directorio donde se guardan `features.parquet` y `manifest.yaml`
- `features.freq`: frecuencia de resample (ej. `5min`)
- `features.rolling_windows`, `features.lag_list`, `features.ema_spans`: listas de ventanas para features

Para pruebas locales conviene usar rutas relativas dentro del repo (ya se
incluyen ejemplos en `src/vapi-modelo-predictivo-apis-dev/static/excel/`).

## Cómo ejecutar
1) Desde la raíz del repo, con el venv activado:

```powershell
python src\run_feature_pipeline.py
# o con config personalizado
python src\run_feature_pipeline.py src\tmp_config.yaml
```

2) Salida esperada (al finalizar):

- `feature_pipeline_output/features.parquet` (Parquet con todas las features por `api_name`/`familia`)
- `feature_pipeline_output/manifest.yaml` (filas/columnas/ruta)

Puedes inspeccionar los primeros 50 registros con la utilidad incluida:

```powershell
python src\scripts\read_parquet.py -p feature_pipeline_output\features.parquet --head 50 --to-excel feature_pipeline_output\features_top50.xlsx
```

## Features clave (resumen técnico)
El pipeline genera muchas columnas; aquí las más importantes y su significado:

- `llamados`: valor agregado del periodo (resample sum)
- `lag_{k}`: valor desplazado k periodos atrás (por ejemplo `lag_1`)
- `prev_day`, `prev_week`: valor del mismo intervalo en el día anterior / semana anterior
- `roll_*_{w}`: agregados (sum/mean/median/min/max/std/q25/q75) sobre ventana de w periodos
- `ema_{span}`: media exponencial con span configurado
- `hour`, `dow`: hora y día de la semana (0=Lunes)
- `hour_sin`, `hour_cos`, `dow_sin`, `dow_cos`: codificaciones cíclicas
- `is_weekend`, `month`, `day_of_month`, `day_of_year` : variables calendario
- `jornada`: 0=mañana (00:00–12:00 exacto), 1=tarde (12:01–23:59)
- `quincena_early`: 1 si el día del mes está entre 14 y 16 (inclusive)
- `quincena_late`: 1 si el día del mes es 29..31 o es 1
- `holiday`: flag de festivo (Colombia) si la librería `holidays` está disponible
- `imputed_flag`: 1 si el timestamp fue imputado (no había dato original en ese periodo)

Además se añadieron las siguientes familias de features históricas (solicitadas):

- Prefijo `prev_dia_com_*`: métricas (sum, mean, median, max, min, std, q25, q75) calculadas sobre el día calendario completo anterior (00:00–23:59:59) para la misma `api_name`/`familia`.
- Prefijo `prev_dow_com_*`: mismas métricas pero sobre la semana calendario previa (lunes–domingo).
- Prefijo `prev_dow_interval_*`: mismas métricas calculadas tomando el mismo intervalo horario en cada día de la semana previa (por ejemplo, si el registro es 19:00, se toman los 19:00 de cada día de la semana previa y se agregan).
- Prefijo `prev_dow_day_*`: métricas calculadas concatenando el día completo (00:00–23:59:59) de la misma weekday en las últimas 4 semanas (4 ocurrencias del mismo weekday), y luego agregando.

Notas sobre estas agregaciones:
- Se calculan por `api_name`/`familia` sin mezclar datos entre APIs (no hay fuga entre series).
- Para eficiencia se emplean agrupaciones por fecha/semana y reindexados; si tu dataset es muy grande es recomendable ejecutar el pipeline en una máquina con suficiente memoria o adaptar la lógica a procesamiento por chunks.

## Inspección y pruebas rápidas
- Para listar columnas y esquema:

```powershell
python -c "import pandas as pd; df = pd.read_parquet('feature_pipeline_output\features.parquet'); print(df.columns.tolist())"
```

- Mostrar primeras filas:

```powershell
python -c "import pandas as pd; df = pd.read_parquet('feature_pipeline_output\features.parquet'); print(df.head().T)"
```

## Errores comunes y soluciones
- FileNotFoundError al leer archivos de ejemplo: asegúrate de que `historic_path` en `config.yaml` apunta a rutas válidas (recomendado: rutas relativas dentro del repo durante el desarrollo).
- Problemas con `holidays` o paquetes privados: instala dependencias desde `src/requirements.txt` y `src/requirements-private.txt` si aplica.
- ExecutionPolicy bloqueo en PowerShell al activar venv: ejecutar `Set-ExecutionPolicy -Scope CurrentUser -ExecutionPolicy RemoteSigned` (requiere permisos) o usar `.\.venv\Scripts\Activate.bat` en CMD.

## Desarrollo y modificaciones
- El núcleo de la lógica está en `build_features` dentro de `pipeline.py`. Si quieres añadir más agregados históricos (por ejemplo ventanas especiales), implementa transformaciones vectorizadas por fecha/semana para mantener performance.
- Family-level aggregates se generan en `build_and_save_features` y se unen por `familia`.

## Próximos pasos sugeridos
- Añadir tests unitarios mínimos para verificar que columnas nuevas se generan y que no hay fuga entre APIs.
- Crear un script `ci` ligero que ejecute el pipeline sobre un subconjunto (sanity check) y valide schema.

Si quieres, puedo:

- Añadir ejemplos concretos de `config.yaml` y `tmp_config.yaml` para ejecutar con datos de ejemplo.
- Implementar tests unitarios (pytest) que validen las nuevas columnas históricas y la ausencia de fuga entre APIs.

---
Pequeña nota: la documentación extendida del set de features también está disponible en `src/vapi-modelo-predictivo-apis-dev/FEATURES_DEFINITIONS.md` (archivo técnico con definiciones por feature).
