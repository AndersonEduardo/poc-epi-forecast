# Tutorial de Uso e Deploy na AWS

Este guia descreve como outro time pode clonar este repositório e subir a aplicação na própria conta AWS, usando Terraform, ECR, ECS Fargate, ALB, S3, CloudWatch Logs e GitHub Actions com OIDC.

## 1. Visão Geral

Arquitetura provisionada:

```text
GitHub Actions -> Amazon ECR -> ECS Fargate -> S3 privado
                                      |
                                      v
                              Application Load Balancer
```

Restrições importantes da V1:

- ECS roda com `desired_count = 1`.
- FastAPI e scheduler rodam no mesmo container.
- Uvicorn usa um único worker.
- Não há NAT Gateway para reduzir custo.
- A task ECS roda em subnets públicas com IP público, mas aceita tráfego na porta da aplicação somente a partir do security group do ALB.
- O bucket S3 da aplicação permanece privado.

## 2. Pré-requisitos

Na máquina de quem vai fazer o primeiro deploy:

- Git: [tutorial oficial de instalação](https://git-scm.com/downloads)
- Docker Desktop ou Docker daemon funcionando: [instalação do Docker Desktop](https://docs.docker.com/desktop/) e [instalação no macOS](https://docs.docker.com/desktop/setup/install/mac-install/)
- AWS CLI v2: [instalação oficial da AWS CLI](https://docs.aws.amazon.com/cli/latest/userguide/getting-started-install.html)
- Terraform `>= 1.6`: [instalação oficial do Terraform](https://developer.hashicorp.com/terraform/install)
- Python 3.12: [downloads oficiais do Python](https://www.python.org/downloads/)
- `uv`: [instalação oficial do uv](https://docs.astral.sh/uv/getting-started/installation/)
- Conta AWS com permissão para criar: S3, ECR, IAM, VPC, subnets, security groups, ALB, ECS Fargate e CloudWatch Logs
- Repositório GitHub com Actions habilitado

Teste básico:

```bash
docker info
terraform version
aws --version
uv --version
```

## 3. Clonar e Validar Localmente

```bash
git clone https://github.com/OWNER/poc-epi-forecast.git
cd poc-epi-forecast
uv sync --extra dev
uv run pytest
uv run ruff check .
```

Opcionalmente, rode a API local:

```bash
uv run uvicorn app.main:app --host 127.0.0.1 --port 8000
```

Em outro terminal:

```bash
curl http://127.0.0.1:8000/health
curl http://127.0.0.1:8000/ready
```

## 4. Configurar Credenciais AWS Locais

Use um profile da conta AWS do time responsável. Não reutilize credenciais de outro ambiente.

Com access keys:

```bash
aws configure --profile epi-forecast-dev
```

Ou, se a conta usa SSO:

```bash
aws configure sso --profile epi-forecast-dev
aws sso login --profile epi-forecast-dev
```

Ative o profile no terminal:

```bash
export AWS_PROFILE=epi-forecast-dev
export AWS_REGION=sa-east-1
aws sts get-caller-identity
```

Confirme que a conta exibida é a conta correta do time.

## 5. Bootstrap Terraform

O bootstrap cria recursos usados antes da aplicação:

- bucket S3 para state Terraform
- ECR repository
- GitHub OIDC provider, se não existir
- IAM Role para GitHub Actions

Crie o arquivo local de variáveis:

```bash
cd infrastructure/terraform/bootstrap
cp environments/dev.tfvars.example environments/dev.tfvars
```

Edite `environments/dev.tfvars`:

```hcl
aws_region                  = "sa-east-1"
project_name                = "epi-forecast"
environment                 = "dev"
terraform_state_bucket_name = "NOME-GLOBAL-UNICO-DO-BUCKET-TFSTATE"
ecr_repository_name         = "epi-forecast-api"
github_owner                = "OWNER_DO_GITHUB"
github_repository           = "poc-epi-forecast"
github_branch               = "main"
```

O nome do bucket precisa ser globalmente único na AWS. Exemplo:

```hcl
terraform_state_bucket_name = "nome-do-time-epi-forecast-dev-tfstate"
```

Se a conta AWS já tiver um GitHub OIDC provider, informe:

```hcl
existing_github_oidc_provider_arn = "arn:aws:iam::ACCOUNT_ID:oidc-provider/token.actions.githubusercontent.com"
```

Inicialize, valide e aplique:

```bash
terraform init
terraform fmt -check -recursive
terraform validate
terraform plan -var-file=environments/dev.tfvars
terraform apply -var-file=environments/dev.tfvars
terraform output
```

Guarde os outputs:

```text
ecr_repository_url
github_actions_role_arn
terraform_state_bucket_name
github_oidc_provider_arn
```

## 6. Publicar a Primeira Imagem no ECR

Volte para a raiz do repositório:

```bash
cd /caminho/para/poc-epi-forecast
```

Defina variáveis:

```bash
AWS_REGION=sa-east-1
ECR_REPOSITORY=epi-forecast-api
ACCOUNT_ID=$(aws sts get-caller-identity --query Account --output text)
IMAGE_URI="${ACCOUNT_ID}.dkr.ecr.${AWS_REGION}.amazonaws.com/${ECR_REPOSITORY}:sha-initial"
```

Login no ECR:

```bash
aws ecr get-login-password --region "$AWS_REGION" \
  | docker login --username AWS --password-stdin "${ACCOUNT_ID}.dkr.ecr.${AWS_REGION}.amazonaws.com"
```

Build e push:

```bash
docker build --platform linux/amd64 -t "$IMAGE_URI" .
docker push "$IMAGE_URI"
echo "$IMAGE_URI"
```

Guarde o valor de `IMAGE_URI`; ele será usado no Terraform da aplicação.

## 7. Application Terraform

Este stack cria:

- bucket S3 privado da aplicação
- VPC simples
- 2 subnets públicas
- internet gateway
- ALB público
- target group com health check em `/health`
- ECS cluster
- ECS task definition
- ECS service Fargate com 1 task
- IAM task execution role
- IAM task role
- CloudWatch Log Group

Crie o arquivo local de variáveis:

```bash
cd infrastructure/terraform/application
cp environments/dev.tfvars.example environments/dev.tfvars
```

Edite `environments/dev.tfvars`:

```hcl
aws_region          = "sa-east-1"
project_name        = "epi-forecast"
environment         = "dev"
app_bucket_name     = "NOME-GLOBAL-UNICO-DO-BUCKET-APP"
ecr_repository_name = "epi-forecast-api"
container_image     = "ACCOUNT_ID.dkr.ecr.sa-east-1.amazonaws.com/epi-forecast-api:sha-initial"
desired_count       = 1
cpu                 = 512
memory              = 2048
```

Exemplo de bucket:

```hcl
app_bucket_name = "nome-do-time-epi-forecast-dev-app"
```

Se houver domínio e certificado ACM:

```hcl
certificate_arn = "arn:aws:acm:sa-east-1:ACCOUNT_ID:certificate/..."
```

Se quiser proteger a API com `X-API-Key`, crie antes um parâmetro SSM SecureString:

```bash
aws ssm put-parameter \
  --name "/epi-forecast/dev/api-key" \
  --type "SecureString" \
  --value "VALOR-DA-API-KEY" \
  --region sa-east-1
```

Depois informe no `.tfvars`:

```hcl
api_key_ssm_parameter_arn = "arn:aws:ssm:sa-east-1:ACCOUNT_ID:parameter/epi-forecast/dev/api-key"
```

Aplique:

```bash
terraform init
terraform fmt -check -recursive
terraform validate
terraform plan -var-file=environments/dev.tfvars
terraform apply -var-file=environments/dev.tfvars
terraform output
```

Guarde os outputs:

```text
alb_dns_name
app_bucket_name
ecr_repository_url
ecs_cluster_name
ecs_service_name
ecs_task_definition_family
ecs_container_name
```

## 8. Testar a Aplicação Implantada

Use o output `alb_dns_name`:

```bash
ALB_DNS_NAME="$(terraform output -raw alb_dns_name)"
curl "http://${ALB_DNS_NAME}/health"
curl "http://${ALB_DNS_NAME}/ready"
```

Esperado:

```json
{"status":"ok"}
```

e:

```json
{"status":"ready","storage":true,"model_loaded":true}
```

Confira o ECS:

```bash
aws ecs describe-services \
  --cluster "$(terraform output -raw ecs_cluster_name)" \
  --services "$(terraform output -raw ecs_service_name)" \
  --region sa-east-1 \
  --query 'services[0].{desired:desiredCount,running:runningCount,pending:pendingCount,status:status}'
```

Esperado:

```json
{
  "desired": 1,
  "running": 1,
  "pending": 0,
  "status": "ACTIVE"
}
```

## 9. Configurar GitHub Actions

No GitHub:

```text
Repository -> Settings -> Environments -> New environment
```

Crie o environment:

```text
prod
```

Depois, no environment `prod`, crie as **Environment variables**:

```text
AWS_ROLE_ARN        = output github_actions_role_arn do bootstrap
AWS_REGION          = sa-east-1
ECR_REPOSITORY      = epi-forecast-api
ECS_CLUSTER         = output ecs_cluster_name da application
ECS_SERVICE         = output ecs_service_name da application
ECS_TASK_DEFINITION = output ecs_task_definition_family da application
ECS_CONTAINER_NAME  = output ecs_container_name da application
```

Não coloque esses valores em Secrets, a menos que o time decida tratar algum deles como sensível. O workflow atual lê `vars.*`.

## 10. Observação Importante Sobre GitHub OIDC

Repositórios criados depois de 15 de julho de 2026 podem usar subject OIDC imutável com IDs no formato:

```text
repo:OWNER@OWNER_ID/REPO@REPO_ID:environment:prod
```

Por isso a trust policy do Terraform bootstrap aceita também padrões com `*` depois do owner e do repositório. Se o deploy falhar em:

```text
Not authorized to perform sts:AssumeRoleWithWebIdentity
```

verifique:

- `AWS_ROLE_ARN` no GitHub environment `prod`
- nome exato do environment `prod`
- `github_owner` e `github_repository` em `bootstrap/environments/dev.tfvars`
- trust policy da role:

```bash
aws iam get-role \
  --role-name epi-forecast-dev-github-actions \
  --query 'Role.AssumeRolePolicyDocument.Statement[0].Condition'
```

## 11. Executar Deploy via GitHub Actions

Qualquer push na branch `main` dispara o workflow:

```text
.github/workflows/deploy.yml
```

Fluxo do deploy:

1. checkout
2. configura Python/uv
3. assume a role AWS via OIDC
4. login no ECR
5. instala dependências
6. roda testes
7. cria a imagem Docker
8. faz push da imagem com tag `sha-${GITHUB_SHA}`
9. registra uma nova ECS task definition
10. atualiza ECS service
11. aguarda estabilização

Para disparar manualmente uma nova execução via commit vazio:

```bash
git commit --allow-empty -m "Trigger deploy"
git push
```

## 12. Logs e Operação

Logs da aplicação:

```bash
aws logs tail /ecs/epi-forecast-dev --follow --region sa-east-1
```

Status ECS:

```bash
aws ecs describe-services \
  --cluster epi-forecast-dev \
  --services epi-forecast-dev \
  --region sa-east-1 \
  --query 'services[0].{desired:desiredCount,running:runningCount,pending:pendingCount,status:status}'
```

Última task:

```bash
aws ecs list-tasks \
  --cluster epi-forecast-dev \
  --service-name epi-forecast-dev \
  --region sa-east-1
```

## 13. Rollback

Liste imagens no ECR:

```bash
aws ecr describe-images \
  --repository-name epi-forecast-api \
  --region sa-east-1 \
  --query 'imageDetails[].imageTags[]' \
  --output table
```

Para voltar para uma task definition revision anterior:

```bash
aws ecs update-service \
  --cluster epi-forecast-dev \
  --service epi-forecast-dev \
  --task-definition epi-forecast-dev:REVISION \
  --region sa-east-1

aws ecs wait services-stable \
  --cluster epi-forecast-dev \
  --services epi-forecast-dev \
  --region sa-east-1
```

Depois teste:

```bash
curl "http://${ALB_DNS_NAME}/health"
curl "http://${ALB_DNS_NAME}/ready"
```

## 14. Cuidados de Git

Não faça commit de:

- `*.tfvars`
- `.env`
- `.terraform/`
- `*.tfstate`
- credenciais AWS

O repositório já possui `.gitignore` para esses casos, mas sempre confira:

```bash
git status --short
```
