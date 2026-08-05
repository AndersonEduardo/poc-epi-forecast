# Terraform Application

Creates the deployable AWS V1:

- private S3 bucket for data, jobs, predictions, and model objects
- ECS Fargate cluster, task definition, and service
- one public ALB with `/health` target health check
- public subnets without NAT Gateway for lower fixed cost
- ECS task role scoped to the application bucket prefixes
- CloudWatch logs

The ECS service intentionally runs `desired_count = 1` because the FastAPI process and APScheduler run in the same container. Scaling to multiple tasks requires separating the scheduler or adding distributed coordination.

```bash
cd infrastructure/terraform/application
cp environments/dev.tfvars.example environments/dev.tfvars
terraform init
terraform fmt -check -recursive
terraform validate
terraform plan -var-file=environments/dev.tfvars
terraform apply -var-file=environments/dev.tfvars
terraform output
```

For remote state, configure the S3 backend after running `bootstrap`. Do not commit local `.tfvars` files containing account-specific values.
