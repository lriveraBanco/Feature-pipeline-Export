# Training pipeline (esqueleto)

Este directorio contiene un scaffold mínimo del pipeline de entrenamiento pensado
para integrarse en el ciclo MLOps: preprocesado, entrenamiento, evaluación y
salida de artefactos.

Archivos principales
- `training_pipeline/pipeline.py`: orquestador ejecutable con `python -m training_pipeline.pipeline`.
- `training_pipeline/preprocess.py`: carga y prepara X, y desde `features.parquet`.
- `training_pipeline/train.py`: helper para entrenar y guardar modelos con joblib.
- `training_pipeline/evaluate.py`: métricas básicas (MAE, RMSE).

Requisitos
Requisitos
- Preferible: la librería core `training-pipeline-bc` (si está disponible en su
  artifactory privado) provee el orquestador y utilidades recomendadas. Para
  instalar desde el índice privado de la organización:

```powershell
python -m pip install training-pipeline-bc -i https://artifactory.apps.bancolombia.com/api/pypi/pypi-bancolombia/simple --trusted-host artifactory.apps.bancolombia.com
```

- Fallback local: si no quiere o no puede instalar `training-pipeline-bc`, el
  orquestador incluido en este repositorio ejecutará una versión mínima local
  que requiere `scikit-learn` y `joblib` para entrenar y serializar el modelo:

```powershell
python -m pip install scikit-learn joblib
```

Ejemplo de ejecución local
1. Asegúrate de haber generado `feature_pipeline_output/features.parquet` con el feature-pipeline.
2. Ejecuta (desde la raíz del repo):
```powershell
python -m training_pipeline.pipeline --features feature_pipeline_output/features.parquet --output feature_pipeline_output/train
```

Salida
- `feature_pipeline_output/train/model.joblib` (modelo entrenado)
- Mensaje de evaluación impreso en consola con métricas MAE y RMSE.

Extensiones MLOps sugeridas
- Guardar un snapshot del `config.yaml` y del `manifest.yaml` junto al artefacto.
- Subir el modelo a un registry (MLflow, DVC, S3) y registrar métricas.
- Añadir pipeline CI que ejecute `python -m training_pipeline.pipeline` con datos de muestra.
