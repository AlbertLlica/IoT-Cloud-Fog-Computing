variable "project_id" {
  description = "ID del proyecto GCP"
  type        = string
}

variable "region" {
  description = "Región GCP"
  type        = string
  default     = "us-central1"
}

variable "backend_image" {
  description = "Imagen Docker del backend IA"
  type        = string
}

variable "frontend_image" {
  description = "Imagen Docker del frontend web"
  type        = string
}
