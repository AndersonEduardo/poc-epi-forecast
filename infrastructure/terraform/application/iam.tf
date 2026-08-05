data "aws_iam_policy_document" "ecs_tasks_assume_role" {
  statement {
    actions = ["sts:AssumeRole"]

    principals {
      type        = "Service"
      identifiers = ["ecs-tasks.amazonaws.com"]
    }
  }
}

resource "aws_iam_role" "task_execution" {
  name               = "${var.project_name}-${var.environment}-task-execution"
  assume_role_policy = data.aws_iam_policy_document.ecs_tasks_assume_role.json
}

resource "aws_iam_role_policy_attachment" "task_execution" {
  role       = aws_iam_role.task_execution.name
  policy_arn = "arn:aws:iam::aws:policy/service-role/AmazonECSTaskExecutionRolePolicy"
}

data "aws_iam_policy_document" "task_execution_extra" {
  statement {
    actions   = ["ssm:GetParameters", "ssm:GetParameter"]
    resources = var.api_key_ssm_parameter_arn == "" ? [] : [var.api_key_ssm_parameter_arn]
  }
}

resource "aws_iam_policy" "task_execution_extra" {
  count = var.api_key_ssm_parameter_arn == "" ? 0 : 1

  name   = "${var.project_name}-${var.environment}-task-execution-extra"
  policy = data.aws_iam_policy_document.task_execution_extra.json
}

resource "aws_iam_role_policy_attachment" "task_execution_extra" {
  count = var.api_key_ssm_parameter_arn == "" ? 0 : 1

  role       = aws_iam_role.task_execution.name
  policy_arn = aws_iam_policy.task_execution_extra[0].arn
}

resource "aws_iam_role" "task" {
  name               = "${var.project_name}-${var.environment}-task"
  assume_role_policy = data.aws_iam_policy_document.ecs_tasks_assume_role.json
}

data "aws_iam_policy_document" "task_s3" {
  statement {
    actions   = ["s3:ListBucket"]
    resources = [aws_s3_bucket.app.arn]
  }

  statement {
    actions = [
      "s3:GetObject",
      "s3:PutObject",
      "s3:DeleteObject"
    ]
    resources = [
      "${aws_s3_bucket.app.arn}/data/*",
      "${aws_s3_bucket.app.arn}/models/*",
      "${aws_s3_bucket.app.arn}/predictions/*",
      "${aws_s3_bucket.app.arn}/state/jobs/*"
    ]
  }
}

resource "aws_iam_policy" "task_s3" {
  name   = "${var.project_name}-${var.environment}-task-s3"
  policy = data.aws_iam_policy_document.task_s3.json
}

resource "aws_iam_role_policy_attachment" "task_s3" {
  role       = aws_iam_role.task.name
  policy_arn = aws_iam_policy.task_s3.arn
}
