data "google_project" "current" {}

resource "google_artifact_registry_repository" "iot" {
  location      = var.region
  repository_id = "iot-repo"
  format        = "DOCKER"
}

# Permisos para que Cloud Run pueda pull de imágenes
resource "google_artifact_registry_repository_iam_member" "iot_backend_pull" {
  repository = google_artifact_registry_repository.iot.id
  role       = "roles/artifactregistry.reader"
  member     = "serviceAccount:${google_service_account.backend_sa.email}"
}

resource "google_artifact_registry_repository_iam_member" "iot_default_pull" {
  repository = google_artifact_registry_repository.iot.id
  role       = "roles/artifactregistry.reader"
  member     = "serviceAccount:${data.google_project.current.number}-compute@developer.gserviceaccount.com"
}
