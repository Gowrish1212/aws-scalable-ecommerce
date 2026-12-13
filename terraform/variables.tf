variable "aws_region" {
  type    = string
  default = "ap-south-1"
}

variable "project_name" {
  type    = string
  default = "cloudkart"
}

variable "ecr_image_uri" {
  type    = string
  default = "908861959713.dkr.ecr.ap-south-1.amazonaws.com/cloudkart-web:latest"
}

variable "db_name" {
  type    = string
  default = "ecommerce_db"
}

variable "db_username" {
  type    = string
  default = "admin"
}

variable "db_password" {
  type      = string
  sensitive = true
}

variable "flask_secret_key" {
  type      = string
  sensitive = true
}

variable "s3_bucket_name" {
  type    = string
  default = "cloudkart-assets-908861959713"
}
