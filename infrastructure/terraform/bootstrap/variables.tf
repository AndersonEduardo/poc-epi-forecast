variable "aws_region" {
  description = "AWS region for bootstrap resources."
  type        = string
  default     = "sa-east-1"
}

variable "project_name" {
  description = "Project name used in resource names."
  type        = string
  default     = "epi-forecast"
}

variable "environment" {
  description = "Environment name."
  type        = string
  default     = "dev"
}

variable "terraform_state_bucket_name" {
  description = "Globally unique S3 bucket name for Terraform state."
  type        = string
}

variable "ecr_repository_name" {
  description = "ECR repository name for the application image."
  type        = string
  default     = "epi-forecast-api"
}

variable "github_owner" {
  description = "GitHub owner or organization allowed to assume the CI/CD role."
  type        = string
}

variable "github_repository" {
  description = "GitHub repository allowed to assume the CI/CD role."
  type        = string
}

variable "github_branch" {
  description = "GitHub branch allowed for deployment."
  type        = string
  default     = "main"
}

variable "existing_github_oidc_provider_arn" {
  description = "Existing GitHub OIDC provider ARN. Leave empty to create one."
  type        = string
  default     = ""
}

variable "tags" {
  description = "Default tags applied to resources."
  type        = map(string)
  default = {
    ManagedBy = "terraform"
    Project   = "epi-forecast"
  }
}
