resource "google_cloud_run_service" "backend" {
  name     = "iot-backend-ia"
  location = var.region

  template {
    spec {
      service_account_name = google_service_account.backend_sa.email

      containers {
        image = var.backend_image

        resources {
          limits = {
            cpu    = "2"
            memory = "2Gi"
          }
        }

        env {
          name  = "BUCKET_NAME"
          value = google_storage_bucket.images.name
        }

        env {
          name  = "PROCESSED_BUCKET_NAME"
          value = google_storage_bucket.images_processed.name
        }

        env {
          name  = "BQ_DETECTIONS_TABLE"
          value = "${var.project_id}.iot.detections"
        }

        env {
          name  = "BQ_INPUT_IMAGES_TABLE"
          value = "${var.project_id}.iot.images_to_process"
        }
      }

      container_concurrency = 10
    }
  }

  traffic {
    percent         = 100
    latest_revision = true
  }
}

resource "google_cloud_run_service_iam_member" "backend_public" {
  service  = google_cloud_run_service.backend.name
  location = var.region
  role     = "roles/run.invoker"
  member   = "allUsers"
}
