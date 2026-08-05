resource "aws_ecs_cluster" "app" {
  name = "${var.project_name}-${var.environment}"
}

locals {
  container_name = "api"
  environment_variables = [
    { name = "APP_ENV", value = var.environment },
    { name = "APP_HOST", value = "0.0.0.0" },
    { name = "APP_PORT", value = tostring(var.container_port) },
    { name = "LOG_LEVEL", value = "INFO" },
    { name = "STORAGE_BACKEND", value = "s3" },
    { name = "AWS_REGION", value = var.aws_region },
    { name = "S3_BUCKET_NAME", value = aws_s3_bucket.app.bucket },
    { name = "SCHEDULER_ENABLED", value = "true" },
    { name = "SCHEDULER_INTERVAL_SECONDS", value = "60" },
    { name = "MAX_PROCESSING_ATTEMPTS", value = "3" },
    { name = "MODEL_ID", value = "deterministic-baseline-v1" },
    { name = "FORECAST_HORIZON", value = "12" }
  ]
  secrets = var.api_key_ssm_parameter_arn == "" ? [] : [
    { name = "API_KEY", valueFrom = var.api_key_ssm_parameter_arn }
  ]
}

resource "aws_ecs_task_definition" "app" {
  family                   = "${var.project_name}-${var.environment}"
  requires_compatibilities = ["FARGATE"]
  network_mode             = "awsvpc"
  cpu                      = var.cpu
  memory                   = var.memory
  execution_role_arn       = aws_iam_role.task_execution.arn
  task_role_arn            = aws_iam_role.task.arn

  container_definitions = jsonencode([
    {
      name      = local.container_name
      image     = var.container_image
      essential = true
      portMappings = [
        {
          containerPort = var.container_port
          hostPort      = var.container_port
          protocol      = "tcp"
        }
      ]
      environment = local.environment_variables
      secrets     = local.secrets
      logConfiguration = {
        logDriver = "awslogs"
        options = {
          awslogs-group         = aws_cloudwatch_log_group.app.name
          awslogs-region        = var.aws_region
          awslogs-stream-prefix = "ecs"
        }
      }
      healthCheck = {
        command     = ["CMD-SHELL", "python -c \"import urllib.request; urllib.request.urlopen('http://127.0.0.1:${var.container_port}/health', timeout=3)\""]
        interval    = 30
        timeout     = 5
        retries     = 3
        startPeriod = 10
      }
    }
  ])
}

resource "aws_ecs_service" "app" {
  name            = "${var.project_name}-${var.environment}"
  cluster         = aws_ecs_cluster.app.id
  task_definition = aws_ecs_task_definition.app.arn
  desired_count   = var.desired_count
  launch_type     = "FARGATE"

  network_configuration {
    subnets          = aws_subnet.public[*].id
    security_groups  = [aws_security_group.ecs.id]
    assign_public_ip = true
  }

  load_balancer {
    target_group_arn = aws_lb_target_group.app.arn
    container_name   = local.container_name
    container_port   = var.container_port
  }

  depends_on = [aws_lb_listener.http]
}
