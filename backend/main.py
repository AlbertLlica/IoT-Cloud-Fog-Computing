import os
import threading
import time
from pathlib import Path
from uuid import uuid4

from fastapi import FastAPI, HTTPException

from storage import download_image, upload_image
from yolo_detector import detect_people
from bigquery_writer import save_detection, mark_processed
from bigquery_reader import get_next_image_to_process, detection_exists

app = FastAPI()

# Defaults for local/dev (hardcoded per user request)
DEFAULT_PROJECT_ID = "cloud-albert"
DEFAULT_IMAGES_BUCKET = f"{DEFAULT_PROJECT_ID}-iot-images"
DEFAULT_PROCESSED_BUCKET = f"{DEFAULT_PROJECT_ID}-iot-images-processed"
DEFAULT_DATASET = "iot"
DEFAULT_BQ_DETECTIONS_TABLE = f"{DEFAULT_PROJECT_ID}.{DEFAULT_DATASET}.detections"
DEFAULT_BQ_INPUT_IMAGES_TABLE = f"{DEFAULT_PROJECT_ID}.{DEFAULT_DATASET}.images_to_process"

# Buckets
IMAGES_BUCKET = os.environ.get("IMAGES_BUCKET") or os.environ.get("BUCKET_NAME") or DEFAULT_IMAGES_BUCKET
PROCESSED_BUCKET_NAME = (
    os.environ.get("PROCESSED_BUCKET_NAME")
    or os.environ.get("IMAGE_TO_PROCESSED_BUCKET")
    or DEFAULT_PROCESSED_BUCKET
)
IMAGES_PREFIX = os.environ.get("IMAGES_PREFIX", "").rstrip("/")

# BigQuery
BQ_DETECTIONS_TABLE = os.environ.get("BQ_DETECTIONS_TABLE") or DEFAULT_BQ_DETECTIONS_TABLE
BQ_INPUT_IMAGES_TABLE = os.environ.get("BQ_INPUT_IMAGES_TABLE") or DEFAULT_BQ_INPUT_IMAGES_TABLE
PROCESS_INTERVAL_SECONDS = int(os.environ.get("PROCESS_INTERVAL_SECONDS", "60"))
ENABLE_BACKGROUND_PROCESS = os.environ.get("ENABLE_BACKGROUND_PROCESS", "true").lower() == "true"


@app.get("/analyze-next")
def analyze_next():
    if not IMAGES_BUCKET:
        raise HTTPException(500, "IMAGES_BUCKET not set")
    if not BQ_DETECTIONS_TABLE:
        raise HTTPException(500, "BQ_DETECTIONS_TABLE not set")
    if not BQ_INPUT_IMAGES_TABLE:
        raise HTTPException(500, "BQ_INPUT_IMAGES_TABLE not set")

    # 1. Obtener siguiente imagen pendiente desde BigQuery
    next_item = get_next_image_to_process()
    if not next_item:
        raise HTTPException(404, "No pending images to process")
    image_name = next_item["image_name"]
    device_id = next_item.get("device_id")

    # Si las imágenes están en una carpeta (ej. uploads/), se antepone el prefijo sólo para acceder en GCS.
    blob_name = image_name
    if IMAGES_PREFIX and not image_name.startswith(f"{IMAGES_PREFIX}/") and not image_name.startswith(IMAGES_PREFIX):
        blob_name = f"{IMAGES_PREFIX}/{image_name}"

    # Dedupe defensivo: si ya existe en detections (por inserción previa/streaming), marcamos processed y salimos.
    if detection_exists(image_name, alt_names=[blob_name]):
        mark_processed(BQ_INPUT_IMAGES_TABLE, image_name, alt_names=[blob_name])
        raise HTTPException(404, "No pending images to process")  # evita reprocesar en loop

    image_path = download_image(IMAGES_BUCKET, blob_name)

    # Corre detección y obtiene imagen anotada
    persons, annotated_path = detect_people(image_path)

    # Sube la imagen procesada/anotada (misma ruta/blob_name en bucket processed)
    processed_uri = upload_image(PROCESSED_BUCKET_NAME, annotated_path, blob_name)

    # Guardamos detección con el nombre original y registramos URI procesada
    save_detection(
        image_name,
        persons,
        device_id=device_id,
        processed_local_path=None,  # ya subido arriba
        dest_name=blob_name,
        processed_bucket=PROCESSED_BUCKET_NAME,
    )
    # Marcamos como procesada en tabla de entrada
    # Marcamos como procesada en tabla de entrada (probamos con nombre original y blob con prefijo)
    mark_result = mark_processed(BQ_INPUT_IMAGES_TABLE, image_name, alt_names=[blob_name])
    if mark_result == 0:
        # Evitamos reprocesar en bucle y dejamos trazas claras
        raise HTTPException(
            500,
            f"No se pudo marcar como procesada la imagen {image_name} en {BQ_INPUT_IMAGES_TABLE}. Verifica image_name.",
        )

    return {
        "input_image": image_name,
        "processed_image": processed_uri,
        "persons_detected": persons,
        "device_id": device_id,
    }


def _process_loop():
    """Loop en hilo separado para procesar imágenes pendientes periódicamente."""
    while True:
        try:
            analyze_next()
        except HTTPException as e:
            # No pending images or missing envs: log and continue
            print(f"Loop → HTTPException: {e.detail}")
            if e.status_code == 404:
                time.sleep(PROCESS_INTERVAL_SECONDS)
        except Exception as e:
            print(f"Loop → error inesperado: {e}")
        time.sleep(PROCESS_INTERVAL_SECONDS)


@app.on_event("startup")
def start_background():
    if ENABLE_BACKGROUND_PROCESS:
        t = threading.Thread(target=_process_loop, daemon=True)
        t.start()


@app.get("/health")
def health():
    """Health simple para Cloud Run / local."""
    required = []
    for key, val in {
        "IMAGES_BUCKET": IMAGES_BUCKET,
        "PROCESSED_BUCKET_NAME": PROCESSED_BUCKET_NAME,
        "BQ_DETECTIONS_TABLE": BQ_DETECTIONS_TABLE,
    }.items():
        if val:
            continue
        required.append(key)

    status = "ok" if not required else "missing_env"
    return {"status": status, "missing": required}


@app.get("/")
def root():
    """Endpoint de cortesía para Cloud Run cuando se visita la raíz."""
    return {
        "service": "iot-backend",
        "endpoints": ["/health", "/analyze-next"],
        "docs": "/docs",
    }
