resource "google_cloud_run_service" "frontend" {
  name     = "iot-dashboard"
  location = var.region

  template {
    spec {
      service_account_name = google_service_account.frontend_sa.email

      containers {
        image = var.frontend_image

        resources {
          limits = {
            cpu    = "1"
            memory = "256Mi"
          }
        }

        env {
          name  = "BQ_SENSOR_TABLE"
          value = "${var.project_id}.iot.sensor_avg"
        }

        env {
          name  = "BQ_DETECTIONS_TABLE"
          value = "${var.project_id}.iot.detections"
        }

        env {
          name  = "PROCESSED_BUCKET_NAME"
          value = "${var.project_id}-iot-images-processed"
        }
      }

      container_concurrency = 20
    }
  }

  traffic {
    percent         = 100
    latest_revision = true
  }
}

resource "google_cloud_run_service_iam_member" "frontend_public" {
  service  = google_cloud_run_service.frontend.name
  location = var.region
  role     = "roles/run.invoker"
  member   = "allUsers"
}
