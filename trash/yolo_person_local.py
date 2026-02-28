"""
Script para detección local de personas usando YOLOv8 de la librería `ultralytics`.

Por defecto usa el modelo público `yolov8n.pt` (se descarga automáticamente).
Puedes pasar tu propio .pt entrenado con --model.

Uso:
  python yolo_person_local.py --image ruta/a/imagen.jpg
  python yolo_person_local.py --video ruta/a/video.mp4
  python yolo_person_local.py --camera 0  # índice de cámara
  python yolo_person_local.py --image img.jpg --model best.pt  # modelo propio
C:/Users/JUASJUAS/Desktop/5to/B/Cloud/Final/backend/image.png
Requisitos:
  pip install -r requirements.txt
"""
import argparse
from pathlib import Path

import cv2
from ultralytics import YOLO


def load_model(model_path: Path | str) -> YOLO:
    # Para modelos públicos de ultralytics, se permite pasar el nombre (ej. "yolov8n.pt")
    if isinstance(model_path, str):
        return YOLO(model_path)

    if not model_path.exists():
        raise FileNotFoundError(f"No se encontró el modelo en: {model_path}")
    return YOLO(str(model_path))


def get_class_name(class_id: int, class_names) -> str:
    """Obtiene el nombre de clase dado el id, compatible con list o dict."""
    if isinstance(class_names, dict):
        return str(class_names.get(class_id, "")).lower()
    if isinstance(class_names, list):
        return str(class_names[class_id] if class_id < len(class_names) else "").lower()
    return ""


def classify_object(class_name: str) -> str | None:
    """Filtra solo clases relevantes: persona, laptop y celular (COCO)."""
    if class_name == "person":
        return "person"
    if class_name == "laptop":
        return "laptop"
    if class_name == "cell phone":
        return "cell_phone"
    return None


def draw_boxes(frame, boxes, class_names):
    colors = {
        "person": (0, 200, 0),  # verde
        "laptop": (255, 165, 0),  # naranja
        "cell_phone": (30, 30, 255),  # rojo
    }
    for box in boxes:
        cls = int(box.cls[0])
        class_name = get_class_name(cls, class_names)
        category = classify_object(class_name)
        if category is None:
            continue

        x1, y1, x2, y2 = map(int, box.xyxy[0])
        color = colors.get(category, (255, 255, 255))
        label = f"{category} {box.conf[0]:.2f}"
        cv2.rectangle(frame, (x1, y1), (x2, y2), color, 2)
        cv2.putText(
            frame,
            label,
            (x1, max(y1 - 5, 15)),
            cv2.FONT_HERSHEY_SIMPLEX,
            0.6,
            color,
            2,
        )
    return frame


def process_image(model: YOLO, image_path: Path):
    frame = cv2.imread(str(image_path))
    if frame is None:
        raise FileNotFoundError(f"No se pudo leer la imagen: {image_path}")
    results = model(frame)
    persons = laptops = phones = 0
    for r in results:
        for box in r.boxes:
            cls_name = get_class_name(int(box.cls[0]), r.names)
            category = classify_object(cls_name)
            if category == "person":
                persons += 1
            elif category == "laptop":
                laptops += 1
            elif category == "cell_phone":
                phones += 1
        frame = draw_boxes(frame, r.boxes, r.names)
    print(f"Personas detectadas: {persons}")
    print(f"Laptops detectadas: {laptops}")
    print(f"Celulares detectados: {phones}")
    out_path = image_path.with_stem(f"{image_path.stem}_detecciones")
    cv2.imwrite(str(out_path), frame)
    print(f"Imagen con cajas guardada en: {out_path}")


def process_stream(model: YOLO, source: str):
    cap = cv2.VideoCapture(source)
    if not cap.isOpened():
        raise RuntimeError(f"No se pudo abrir la fuente de video: {source}")
    class_names = model.names
    while True:
        ret, frame = cap.read()
        if not ret:
            break
        results = model(frame, verbose=False)
        persons = laptops = phones = 0
        for r in results:
            for box in r.boxes:
                cls_name = get_class_name(int(box.cls[0]), class_names)
                category = classify_object(cls_name)
                if category == "person":
                    persons += 1
                elif category == "laptop":
                    laptops += 1
                elif category == "cell_phone":
                    phones += 1
            frame = draw_boxes(frame, r.boxes, class_names)
        overlay = f"personas: {persons} | laptops: {laptops} | celulares: {phones}"
        cv2.putText(
            frame,
            overlay,
            (10, 25),
            cv2.FONT_HERSHEY_SIMPLEX,
            0.7,
            (255, 255, 255),
            2,
        )
        cv2.imshow("Person detection - q para salir", frame)
        if cv2.waitKey(1) & 0xFF == ord("q"):
            break
    cap.release()
    cv2.destroyAllWindows()


def parse_args():
    parser = argparse.ArgumentParser(description="Detección local de personas con YOLOv8 y modelo entrenado.")
    group = parser.add_mutually_exclusive_group(required=True)
    group.add_argument("--image", type=Path, help="Ruta a imagen local")
    group.add_argument("--video", type=Path, help="Ruta a video local")
    group.add_argument("--camera", type=int, help="Índice de cámara (0 por defecto)")
    parser.add_argument(
        "--model",
        type=str,
        default="yolov8n.pt",
        help="Nombre o ruta al modelo YOLOv8 (por defecto: yolov8n.pt de la librería)",
    )
    return parser.parse_args()


def main():
    args = parse_args()
    model = load_model(args.model)

    if args.image:
        process_image(model, args.image)
    elif args.video:
        process_stream(model, str(args.video))
    else:
        cam_index = 0 if args.camera is None else args.camera
        process_stream(model, cam_index)


if __name__ == "__main__":
    main()
