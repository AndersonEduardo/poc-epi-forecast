# Terraform Bootstrap

Creates the resources needed before the application stack:

- Terraform state bucket with versioning, encryption, and public access block
- ECR repository
- GitHub OIDC provider, unless an existing provider ARN is supplied
- GitHub Actions IAM role for CI/CD

GitHub's OIDC provider is unique per AWS account. If it already exists, set `existing_github_oidc_provider_arn` instead of creating a duplicate.

```bash
cd infrastructure/terraform/bootstrap
cp environments/dev.tfvars.example environments/dev.tfvars
terraform init
terraform fmt -check -recursive
terraform validate
terraform apply -var-file=environments/dev.tfvars
terraform output
```
