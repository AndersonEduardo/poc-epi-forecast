output "alb_dns_name" {
  description = "Public ALB DNS name."
  value       = aws_lb.app.dns_name
}

output "app_bucket_name" {
  description = "Application S3 bucket."
  value       = aws_s3_bucket.app.bucket
}

output "ecs_cluster_name" {
  description = "ECS cluster name."
  value       = aws_ecs_cluster.app.name
}

output "ecs_service_name" {
  description = "ECS service name."
  value       = aws_ecs_service.app.name
}

output "ecs_task_definition_family" {
  description = "ECS task definition family."
  value       = aws_ecs_task_definition.app.family
}

output "ecs_container_name" {
  description = "Container name used by ECS deploy workflow."
  value       = local.container_name
}

output "ecr_repository_url" {
  description = "ECR repository URL."
  value       = data.aws_ecr_repository.app.repository_url
}
