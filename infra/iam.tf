resource "google_service_account" "backend_sa" {
  account_id   = "backend-ia-sa"
  display_name = "Backend IA Service Account"
}

resource "google_project_iam_member" "backend_storage" {
  project = var.project_id
  role    = "roles/storage.objectViewer"
  member  = "serviceAccount:${google_service_account.backend_sa.email}"
}

resource "google_project_iam_member" "backend_storage_writer" {
  project = var.project_id
  role    = "roles/storage.objectAdmin"
  member  = "serviceAccount:${google_service_account.backend_sa.email}"
}

resource "google_project_iam_member" "backend_bigquery" {
  project = var.project_id
  role    = "roles/bigquery.dataEditor"
  member  = "serviceAccount:${google_service_account.backend_sa.email}"
}

# Permite crear jobs de BigQuery (INSERT via API)
resource "google_project_iam_member" "backend_bigquery_jobuser" {
  project = var.project_id
  role    = "roles/bigquery.jobUser"
  member  = "serviceAccount:${google_service_account.backend_sa.email}"
}

resource "google_service_account" "frontend_sa" {
  account_id   = "frontend-ia-sa"
  display_name = "Frontend IA Service Account"
}

resource "google_project_iam_member" "frontend_bigquery" {
  project = var.project_id
  role    = "roles/bigquery.dataViewer"
  member  = "serviceAccount:${google_service_account.frontend_sa.email}"
}

resource "google_project_iam_member" "frontend_storage" {
  project = var.project_id
  role    = "roles/storage.objectViewer"
  member  = "serviceAccount:${google_service_account.frontend_sa.email}"
}

# Necesario para que el frontend ejecute consultas (bigquery.jobs.create)
resource "google_project_iam_member" "frontend_bigquery_jobuser" {
  project = var.project_id
  role    = "roles/bigquery.jobUser"
  member  = "serviceAccount:${google_service_account.frontend_sa.email}"
}

# Necesario para firmar URLs en /api/detections (signedUrl)
resource "google_project_iam_member" "frontend_sign_blob" {
  project = var.project_id
  role    = "roles/iam.serviceAccountTokenCreator"
  member  = "serviceAccount:${google_service_account.frontend_sa.email}"
}

# Permite a la propia cuenta de servicio firmar blobs (self-sign)
resource "google_service_account_iam_member" "frontend_sign_self" {
  service_account_id = google_service_account.frontend_sa.name
  role               = "roles/iam.serviceAccountTokenCreator"
  member             = "serviceAccount:${google_service_account.frontend_sa.email}"
}
