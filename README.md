# Proyecto de Monitoreo IoT con Computación en la Niebla y Nube Serverless

Este proyecto implementa una solución completa de IoT que integra **Edge Computing**, **Fog Computing** y **Cloud Computing** (Serverless). Utiliza sensores simulados en el borde, procesamiento intermedio en la niebla para agregación de datos, y servicios en la nube para análisis avanzado (IA) y almacenamiento a largo plazo.

## 🏗️ Arquitectura del Sistema

La solución se divide en tres capas principales:

### 1. Capa Edge (Borde)
*   **Componente**: `edge/sensor_simulator.py`
*   **Función**: Simula 4 sensores (s1, s2, s3, s4) que generan datos de temperatura y humedad.
*   **Salida**: Escribe datos en un archivo local `sensor_data.csv`.

### 2. Capa Fog (Niebla)
*   **Componente**: `fog/fog_processor.py`
*   **Función**:
    *   Lee continuamente los datos del sensor desde el archivo CSV.
    *   Realiza procesamiento de agregación (promedios por ventana de tiempo).
    *   Filtra datos o eventos irrelevantes antes de enviarlos a la nube para ahorrar ancho de banda.
    *   Actúa como puerta de enlace (Gateway) enviando datos procesados vía **MQTT** (TLS) a HiveMQ Cloud.
    *   Opcionalmente inserta datos directamente en BigQuery si se configura.

### 3. Capa Cloud (Nube Serverless)
*   **Protocolo de Ingesta**: MQTT (HiveMQ Cloud).
*   **Backend AI (Serverless)**:
    *   **Servicio**: Google Cloud Run.
    *   **Tecnología**: Python (FastAPI).
    *   **Función**: Procesa imágenes subidas a Cloud Storage usando **YOLOv8** para detección de personas (amenazas potenciales).
*   **Almacenamiento y Análisis**:
    *   **BigQuery**: Almacena metadatos de imágenes procesadas y datos históricos de sensores.
    *   **Cloud Storage**: Almacena imágenes crudas y procesadas.
*   **Frontend**:
    *   **Web**: Next.js alojado en Cloud Run.
    *   **Móvil**: Aplicación Flutter (cliente MQTT y visualización).

---

## 🛠️ Tecnologías y Herramientas

| Categoría | Herramienta | Propósito |
| :--- | :--- | :--- |
| **IaC** | **Terraform** | Aprovisionamiento de infraestructura en GCP. |
| **Computación** | **Google Cloud Run** | Ejecución de contenedores serverless (Backend y Frontend). |
| **Almacenamiento** | **Cloud Storage (GCS)** | Almacenamiento de objetos (imágenes). |
| **Base de Datos** | **BigQuery** | Data Warehouse para analítica de datos IoT. |
| **Mensajería** | **HiveMQ Cloud (MQTT)** | Broker MQTT para comunicación Fog-Cloud. |
| **Contenedores** | **Docker** | Empaquetado de aplicaciones. |
| **IA / Vision** | **YOLOv8** | Detección de objetos/personas en imágenes. |
| **Frontend** | **Next.js / Flutter** | Interfaces de usuario web y móvil. |

---

## ☁️ Infraestructura como Código (IaC)

Toda la infraestructura en la nube se despliega utilizando **Terraform**, garantizando reproducibilidad y gestión de estado.

### Recursos Desplegados
Los archivos de configuración se encuentran en la carpeta `infra/`:
*   **Artifact Registry**: Repositorio privado para imágenes Docker (`artifactregistry.tf`).
*   **Cloud Run Services**:
    *   `cloudrun_backend.tf`: Servicio API Python + YOLO.
    *   `cloudrun_frontend.tf`: Servicio Web Next.js.
*   **BigQuery**: Datasets y Tablas para sensores e imágenes (`bigquery.tf`).
*   **Cloud Storage**: Buckets para entrada/salida de imágenes (`storage.tf`).
*   **IAM**: Gestión de permisos y cuentas de servicio (`iam.tf`).

### Configuración de Terraform
El archivo `variables.tf` define parámetros clave como:
*   `project_id`: ID del proyecto en Google Cloud.
*   `region`: Región de despliegue (ej. `us-central1`).
*   `backend_image`: URI de la imagen Docker para el backend.
*   `frontend_image`: URI de la imagen Docker para el frontend.

---

## 🚀 Cómo Funciona (Flujo de Datos)

1.  **Generación**: El script en `edge/` genera datos simulados en un CSV local.
2.  **Procesamiento Fog**:
    *   El script en `fog/` monitorea el CSV.
    *   Calcula promedios de temperatura/humedad cada 60 segundos.
    *   Publica el resumen en el topic MQTT `test/cloud`.
3.  **Análisis de Imágenes (Serverless)**:
    *   El usuario sube una imagen a través del Frontend o directamente al Bucket.
    *   El Backend (Cloud Run) descarga la imagen.
    *   Ejecuta inferencia con YOLOv8 para contar personas.
    *   Guarda los resultados en BigQuery y la imagen procesada en otro Bucket.
4.  **Visualización**: El Frontend (Next.js) o App Móvil consultan las APIs o suscriben a MQTT para mostrar el estado en tiempo real.

---

## 📦 Despliegue e Instalación

### Prerrequisitos
*   Google Cloud SDK (gcloud) instalado.
*   Terraform instalado.
*   Docker instalado.
*   Cuenta de HiveMQ Cloud (para credenciales MQTT).

### Pasos
1.  **Construir Imágenes Docker**:
    ```bash
    # Backend
    docker build -t gcr.io/PROJECT_ID/backend:latest ./backend
    docker push gcr.io/PROJECT_ID/backend:latest
    
    # Frontend
    docker build -t gcr.io/PROJECT_ID/frontend:latest ./frontend-web
    docker push gcr.io/PROJECT_ID/frontend:latest
    ```

2.  **Desplegar Infraestructura (IaC)**:
    ```bash
    cd infra
    terraform init
    terraform apply -var="project_id=TU_PROYECTO" -var="backend_image=..." -var="frontend_image=..."
    ```

3.  **Ejecutar Simulación Local**:
    *   Iniciar simulador Edge: `python edge/sensor_simulator.py`
    *   Iniciar procesador Fog: `MQTT_HOST=... MQTT_USERNAME=... MQTT_PASSWORD=... python fog/fog_processor.py`
