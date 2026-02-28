resource "google_storage_bucket" "images" {
  name                        = "${var.project_id}-iot-images"
  location                    = "US"
  uniform_bucket_level_access = true
  force_destroy               = true

  lifecycle_rule {
    action {
      type = "Delete"
    }
    condition {
      age = 30
    }
  }
}

resource "google_storage_bucket" "images_processed" {
  name                        = "${var.project_id}-iot-images-processed"
  location                    = "US"
  uniform_bucket_level_access = true
  force_destroy               = true

  lifecycle_rule {
    action {
      type = "Delete"
    }
    condition {
      age = 30
    }
  }
}
