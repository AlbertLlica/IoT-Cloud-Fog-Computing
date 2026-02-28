from google.cloud import storage
from google.auth.exceptions import DefaultCredentialsError
import tempfile
import os

_client = None


def _get_client():
    global _client
    if _client:
        return _client
    try:
        _client = storage.Client()
        return _client
    except DefaultCredentialsError as e:
        raise RuntimeError("GCP credentials not found for Storage client") from e


def get_latest_image(bucket_name: str):
    client = _get_client()
    bucket = client.bucket(bucket_name)
    blobs = list(bucket.list_blobs())

    if not blobs:
        return None

    latest_blob = max(blobs, key=lambda b: b.time_created)

    tmp_file = tempfile.NamedTemporaryFile(delete=False, suffix=".jpg")
    latest_blob.download_to_filename(tmp_file.name)

    return tmp_file.name, latest_blob.name


def download_image(bucket_name: str, blob_name: str) -> str:
    """Descarga un blob específico y retorna la ruta temporal."""
    client = _get_client()
    bucket = client.bucket(bucket_name)
    blob = bucket.blob(blob_name)

    suffix = os.path.splitext(blob_name)[1] or ".jpg"
    tmp_file = tempfile.NamedTemporaryFile(delete=False, suffix=suffix)
    blob.download_to_filename(tmp_file.name)
    return tmp_file.name


def upload_image(bucket_name: str, src_path: str, dest_name: str) -> str:
    """Sube un archivo local al bucket y devuelve su URI gs://."""
    client = _get_client()
    bucket = client.bucket(bucket_name)
    blob = bucket.blob(dest_name)
    blob.upload_from_filename(src_path)
    return f"gs://{bucket_name}/{dest_name}"


def list_images(bucket_name: str):
    """Lista todos los nombres de blobs en el bucket."""
    client = _get_client()
    bucket = client.bucket(bucket_name)
    return [b.name for b in bucket.list_blobs()]
