import os
from typing import Optional

from google.cloud import bigquery
from google.auth.exceptions import DefaultCredentialsError

_client = None

# Defaults aligned with main.py (hardcoded per user request)
DEFAULT_PROJECT_ID = "cloud-albert"
DEFAULT_DATASET = "iot"
DEFAULT_BQ_DETECTIONS_TABLE = f"{DEFAULT_PROJECT_ID}.{DEFAULT_DATASET}.detections"
DEFAULT_BQ_INPUT_IMAGES_TABLE = f"{DEFAULT_PROJECT_ID}.{DEFAULT_DATASET}.images_to_process"


def _get_client():
    global _client
    if _client:
        return _client
    try:
        _client = bigquery.Client()
        return _client
    except DefaultCredentialsError as e:
        raise RuntimeError("GCP credentials not found for BigQuery client") from e

DETECTIONS_TABLE_ID = os.getenv("BQ_DETECTIONS_TABLE") or DEFAULT_BQ_DETECTIONS_TABLE
# Ejemplo de valor: "project-id.iot.images_to_process"
INPUT_IMAGES_TABLE_ID = os.getenv("BQ_INPUT_IMAGES_TABLE") or DEFAULT_BQ_INPUT_IMAGES_TABLE


def get_processed_images() -> set[str]:
    """
    Devuelve un set con los nombres de imágenes que ya han sido procesadas
    (están en la tabla de detecciones).
    """
    if not DETECTIONS_TABLE_ID:
        raise RuntimeError("BQ_DETECTIONS_TABLE not set")

    query = f"""
    SELECT DISTINCT image
    FROM `{DETECTIONS_TABLE_ID}`
    WHERE image IS NOT NULL
    """
    client = _get_client()
    # Si la tabla no existe o está vacía, esto manejará el retorno vacío correctamente
    try:
        rows = client.query(query)
        return {row.image for row in rows}
    except Exception as e:
        print(f"Warning querying BigQuery: {e}")
        return set()


def detection_exists(name: str, alt_names: Optional[list[str]] = None) -> bool:
    """
    Devuelve True si la imagen ya está en detections (considera nombres alternos).
    """
    if not DETECTIONS_TABLE_ID:
        raise RuntimeError("BQ_DETECTIONS_TABLE not set")

    candidates = [name] + ([n for n in (alt_names or []) if n and n != name])
    params = [bigquery.ScalarQueryParameter(f"p{i}", "STRING", n) for i, n in enumerate(candidates)]
    placeholders = ", ".join([f"@p{i}" for i in range(len(candidates))])
    query = f"""
    SELECT 1
    FROM `{DETECTIONS_TABLE_ID}`
    WHERE image IN ({placeholders})
    LIMIT 1
    """
    client = _get_client()
    try:
        rows = client.query(query, job_config=bigquery.QueryJobConfig(query_parameters=params))
        return any(rows)
    except Exception as e:
        print(f"Warning detection_exists BigQuery: {e}")
        return False


def get_next_image_to_process() -> Optional[dict]:
    """
    Devuelve el nombre de la siguiente imagen pendiente (processed es NULL o FALSE)
    de la tabla images_to_process.
    """
    if not INPUT_IMAGES_TABLE_ID:
        raise RuntimeError("BQ_INPUT_IMAGES_TABLE not set")

    query = f"""
    SELECT image_name, device_id
    FROM `{INPUT_IMAGES_TABLE_ID}` t
    WHERE (t.processed IS NULL OR t.processed = FALSE)
      AND NOT EXISTS (
        SELECT 1
        FROM `{INPUT_IMAGES_TABLE_ID}` p
        WHERE p.image_name = t.image_name
          AND p.processed = TRUE
      )
      AND t.image_name NOT IN (
        SELECT image FROM `{DETECTIONS_TABLE_ID}`
        WHERE image IS NOT NULL
      )
    ORDER BY t.timestamp
    LIMIT 1
    """

    client = _get_client()
    try:
        rows = list(client.query(query))
        if not rows:
            return None
        row = rows[0]
        return {"image_name": row.image_name, "device_id": getattr(row, "device_id", None)}
    except Exception as e:
        print(f"Warning querying pending images: {e}")
        return None


# Alias para compatibilidad con main.analyze_next
def next_image_name() -> Optional[str]:
    res = get_next_image_to_process()
    if isinstance(res, dict):
        return res.get("image_name")
    return res
