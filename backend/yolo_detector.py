"""
Detección de personas usando YOLOv8 (Ultralytics).

Modelo por defecto: best.pt (entrenado propio). Se puede cambiar con la variable
de entorno YOLO_MODEL_PATH apuntando a otro .pt o a un modelo público (ej. yolov8n.pt).
"""
import os
import os
import tempfile
from functools import lru_cache

import cv2
from ultralytics import YOLO


@lru_cache(maxsize=1)
def _load_model():
    model_path = os.environ.get("YOLO_MODEL_PATH", "yolov8n.pt")
    return YOLO(model_path)


def detect_people(image_path: str) -> int:
    """
    Detecta personas en una imagen local.
    Retorna (num_personas, ruta_imagen_anotada).
    """
    model = _load_model()
    results = model(image_path, verbose=False)
    persons = 0
    annotated_path = image_path
    for r in results:
        persons += sum(1 for box in r.boxes if r.names[int(box.cls[0])] == "person")

    # Generamos imagen anotada con bounding boxes
    if results:
        annotated = results[0].plot()  # numpy array BGR
        suffix = os.path.splitext(image_path)[1] or ".jpg"
        tmp_file = tempfile.NamedTemporaryFile(delete=False, suffix=suffix)
        cv2.imwrite(tmp_file.name, annotated)
        annotated_path = tmp_file.name

    return persons, annotated_path
