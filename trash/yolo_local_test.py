"""
Script standalone para descargar y probar YOLOv8n con una imagen local.
Uso:
  python yolo_local_test.py --image /ruta/a/imagen.jpg [--model yolov8n.pt]

Requiere: pip install ultralytics opencv-python-headless
"""
import argparse
from pathlib import Path

import cv2

# Inicializa HOG+SVM preentrenado para personas
hog = cv2.HOGDescriptor()
hog.setSVMDetector(cv2.HOGDescriptor_getDefaultPeopleDetector())


def detect_people(image_path: str) -> int:
    image = cv2.imread(image_path)
    if image is None:
        raise FileNotFoundError(f"No se pudo leer la imagen en {image_path}")

    max_side = 800
    h, w = image.shape[:2]
    scale = min(1.0, max_side / max(h, w))
    if scale < 1.0:
        image = cv2.resize(image, (int(w * scale), int(h * scale)))

    rects, _ = hog.detectMultiScale(
        image,
        winStride=(8, 8),
        padding=(8, 8),
        scale=1.05,
    )
    return len(rects)


def main():
    parser = argparse.ArgumentParser(description="Probar detección de personas con OpenCV HOG")
    parser.add_argument("--image", required=True, help="Ruta a la imagen local")
    args = parser.parse_args()

    image_path = Path(args.image)
    if not image_path.exists():
        raise FileNotFoundError(f"Imagen no encontrada: {image_path}")

    persons = detect_people(str(image_path))
    print(f"Personas detectadas: {persons}")


if __name__ == "__main__":
    main()
