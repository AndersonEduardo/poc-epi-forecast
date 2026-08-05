variable "aws_region" {
  description = "AWS region."
  type        = string
  default     = "sa-east-1"
}

variable "project_name" {
  description = "Project name."
  type        = string
  default     = "epi-forecast"
}

variable "environment" {
  description = "Environment name."
  type        = string
  default     = "dev"
}

variable "container_image" {
  description = "Full container image URI including immutable tag."
  type        = string
}

variable "container_port" {
  description = "Container port."
  type        = number
  default     = 8000
}

variable "desired_count" {
  description = "Number of ECS tasks. Keep 1 while scheduler runs in the API container."
  type        = number
  default     = 1

  validation {
    condition     = var.desired_count == 1
    error_message = "V1 must run exactly one task because the scheduler is in-process."
  }
}

variable "cpu" {
  description = "Fargate CPU units."
  type        = number
  default     = 512
}

variable "memory" {
  description = "Fargate memory MiB."
  type        = number
  default     = 2048
}

variable "app_bucket_name" {
  description = "Globally unique private S3 bucket for datasets, jobs, predictions, and models."
  type        = string
}

variable "ecr_repository_name" {
  description = "Existing ECR repository name created by bootstrap."
  type        = string
  default     = "epi-forecast-api"
}

variable "certificate_arn" {
  description = "Optional ACM certificate ARN. When empty, only HTTP listener is created."
  type        = string
  default     = ""
}

variable "api_key_ssm_parameter_arn" {
  description = "Optional SSM Parameter ARN containing the API key."
  type        = string
  default     = ""
}

variable "log_retention_days" {
  description = "CloudWatch log retention in days."
  type        = number
  default     = 30
}

variable "tags" {
  description = "Additional default tags."
  type        = map(string)
  default = {
    ManagedBy = "terraform"
  }
}
