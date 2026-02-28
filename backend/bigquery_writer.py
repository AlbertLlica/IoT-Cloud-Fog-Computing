import os
import time
from datetime import datetime
from typing import Optional, List

from google.cloud import bigquery
from google.auth.exceptions import DefaultCredentialsError
from storage import upload_image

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
INPUT_IMAGES_TABLE_ID = os.getenv("BQ_INPUT_IMAGES_TABLE") or DEFAULT_BQ_INPUT_IMAGES_TABLE
PROCESSED_BUCKET_NAME = os.getenv("PROCESSED_BUCKET_NAME")


def save_detection(
    image_name: str,
    persons: int,
    device_id: Optional[str] = None,
    processed_local_path: Optional[str] = None,
    dest_name: Optional[str] = None,
    processed_bucket: Optional[str] = None,
):
    if not DETECTIONS_TABLE_ID:
        raise RuntimeError("BQ_DETECTIONS_TABLE not set")

    processed_uri = None
    bucket_to_use = processed_bucket or PROCESSED_BUCKET_NAME
    if processed_local_path and bucket_to_use:
        upload_dest = dest_name or image_name
        processed_uri = upload_image(bucket_to_use, processed_local_path, upload_dest)

    client = _get_client()
    row = {
        "timestamp": datetime.utcnow().isoformat(),
        "image": image_name,
        "persons_detected": persons,
        "device_id": device_id,
    }
    errors = client.insert_rows_json(DETECTIONS_TABLE_ID, [row])
    if errors:
        raise RuntimeError(f"BigQuery error inserting detection: {errors}")

    return processed_uri


def mark_processed(table_id: str, image_name: str, alt_names: Optional[List[str]] = None) -> Optional[int]:
    """
    Marca processed=true mediante streaming insert (evita UPDATE sobre streaming buffer).
    Devuelve número de filas afectadas o None si no se pasó tabla.
    """
    if not table_id:
        return None

    client = _get_client()

    candidates = [image_name] + ([n for n in (alt_names or []) if n and n != image_name])

    # Intentamos un UPDATE directo para marcar la fila existente.
    update_sql = f"""
    UPDATE `{table_id}`
    SET processed = TRUE
    WHERE image_name = @image_name
      AND (processed IS NULL OR processed = FALSE)
    """

    for candidate in candidates:
        job_config = bigquery.QueryJobConfig(
            query_parameters=[bigquery.ScalarQueryParameter("image_name", "STRING", candidate)]
        )
        try:
            for attempt in (1, 2):
                update_job = client.query(update_sql, job_config=job_config)
                update_result = update_job.result()
                updated = update_result.num_dml_affected_rows or 0
                if updated:
                    print(f"mark_processed → updated {updated} rows for image_name={candidate}")
                    return updated
                # Si no actualiza, puede ser streaming buffer; reintenta tras breve espera.
                if attempt == 1:
                    time.sleep(5)
        except Exception as e:
            print(f"mark_processed → UPDATE failed ({e}) for image_name={candidate}")

    # No rows updated: devolvemos 0 para que el caller pueda decidir.
    print(f"mark_processed → no rows updated for candidates={candidates}")
    return 0
