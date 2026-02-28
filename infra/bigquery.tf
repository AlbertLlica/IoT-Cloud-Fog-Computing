resource "google_bigquery_dataset" "iot" {
  dataset_id = "iot"
  location   = "US"
}

resource "google_bigquery_table" "sensor_avg" {
  dataset_id = google_bigquery_dataset.iot.dataset_id
  table_id   = "sensor_avg"

  deletion_protection = false

  schema = jsonencode([
    { name = "sensor", type = "STRING", mode = "REQUIRED" },
    { name = "timestamp", type = "TIMESTAMP", mode = "REQUIRED" },
    { name = "avg_temperature", type = "FLOAT", mode = "NULLABLE" },
    { name = "avg_humidity", type = "FLOAT", mode = "NULLABLE" }
  ])
}

resource "google_bigquery_table" "detections" {
  dataset_id = google_bigquery_dataset.iot.dataset_id
  table_id   = "detections"

  deletion_protection = false

  schema = jsonencode([
    { name = "timestamp", type = "TIMESTAMP", mode = "REQUIRED" },
    { name = "image", type = "STRING", mode = "NULLABLE" },
    { name = "persons_detected", type = "INTEGER", mode = "NULLABLE" },
    { name = "device_id", type = "STRING", mode = "NULLABLE" }
  ])
}

resource "google_bigquery_table" "images_to_process" {
  dataset_id = google_bigquery_dataset.iot.dataset_id
  table_id   = "images_to_process"

  deletion_protection = false

  schema = jsonencode([
    { name = "timestamp", type = "TIMESTAMP", mode = "REQUIRED" },
    { name = "image_name", type = "STRING", mode = "REQUIRED" },
    { name = "processed", type = "BOOLEAN", mode = "NULLABLE" },
    { name = "device_id", type = "STRING", mode = "NULLABLE" }
  ])
}
