# Epidemiological Forecast API

V1 de uma API de forecast epidemiologico com FastAPI, upload assincrono, scheduler em processo unico, storage local ou S3, Docker, Terraform e GitHub Actions para deploy em ECS Fargate.

## Desenvolvimento Local

```bash
uv sync --extra dev
uv run uvicorn app.main:app --reload
```

Sem `uv`, instale o pacote em um ambiente Python 3.12:

```bash
pip install -e ".[dev]"
uvicorn app.main:app --reload
```

A API sobe em `http://127.0.0.1:8000`.

## Configuracao

Copie `.env.example` para `.env` se quiser customizar:

```bash
cp .env.example .env
```

Principais variaveis:

```text
APP_ENV=local
APP_HOST=0.0.0.0
APP_PORT=8000
LOG_LEVEL=INFO
API_KEY=
STORAGE_BACKEND=local
LOCAL_STORAGE_PATH=.local_storage
AWS_REGION=sa-east-1
S3_BUCKET_NAME=
SCHEDULER_ENABLED=true
SCHEDULER_INTERVAL_SECONDS=60
MAX_PROCESSING_ATTEMPTS=3
MAX_UPLOAD_SIZE_BYTES=10485760
MODEL_ID=deterministic-baseline-v1
FORECAST_HORIZON=12
```

Quando `API_KEY` estiver preenchida, envie `X-API-Key` nas rotas protegidas. `/health` permanece publico.

### Storage local

```text
STORAGE_BACKEND=local
LOCAL_STORAGE_PATH=.local_storage
```

### Storage S3 em desenvolvimento

Configure credenciais por AWS CLI/SSO, nunca no codigo:

```text
STORAGE_BACKEND=s3
AWS_REGION=sa-east-1
S3_BUCKET_NAME=seu-bucket-dev
```

Em ECS, o `boto3` usa automaticamente a ECS Task Role.

## Fluxo principal

Upload de dataset:

```bash
curl -X POST http://127.0.0.1:8000/datasets \
  -F "file=@tests/fixtures/reference_input.csv;type=text/csv" \
  -F "epidemiological_event=dengue" \
  -F "geographic_scope=Brazil-SP" \
  -F "reference_start=2026-05-03" \
  -F "reference_end=2026-05-31" \
  -F "source=fixture"
```

A resposta retorna `202 Accepted` com `dataset_id` e `job_id`. O APScheduler procura jobs `pending`, executa a inferencia baseline e salva a previsao.

Consultar status:

```bash
curl http://127.0.0.1:8000/jobs/{job_id}
```

Consultar previsao:

```bash
curl http://127.0.0.1:8000/predictions/{prediction_id}
curl http://127.0.0.1:8000/predictions/latest
```

## Contrato do CSV

O CSV minimo precisa das colunas:

```csv
date,cases
2026-05-03,100
2026-05-10,112
```

`date` deve estar em ISO `YYYY-MM-DD`; `cases` deve ser numerico.

## Inferencia local

```bash
uv run python scripts/local_inference.py --input tests/fixtures/reference_input.csv
```

O baseline V1 calcula uma tendencia deterministica usando as observacoes recentes. Ele nao inventa intervalo de incerteza; por isso `lower_bound` e `upper_bound` nao aparecem na previsao.

## Docker

```bash
docker build -t epi-forecast-api .
docker run -p 8000:8000 epi-forecast-api
```

Ou com compose:

```bash
cp .env.example .env
docker compose up --build
```

O container usa um unico worker Uvicorn para evitar multiplas instancias do scheduler.

## Testes

```bash
uv run pytest
uv run ruff check .
```

## Estrutura

- `app/api`: rotas FastAPI.
- `app/scheduler`: APScheduler e processamento de jobs.
- `app/model`: preprocessamento e baseline de inferencia plugavel.
- `app/services`: storage local/S3, metadados e previsoes.
- `tests`: testes unitarios, API e storage.
- `infrastructure/terraform/bootstrap`: state bucket, ECR e OIDC GitHub.
- `infrastructure/terraform/application`: S3, ECS Fargate, ALB, IAM e CloudWatch.
- `.github/workflows`: CI, Terraform plan/apply e deploy.

## AWS

Arquitetura V1:

```text
GitHub Actions -> ECR -> ECS Fargate -> S3
                         |
                         v
                    ALB publico
```

Para reduzir custo, a task ECS roda em subnet publica com IP publico, mas o security group da task aceita a porta `8000` somente a partir do security group do ALB. O bucket S3 fica privado e a aplicacao acessa AWS por IAM Role.

Restricoes importantes:

- `desired_count = 1`
- sem autoscaling
- um worker Uvicorn
- FastAPI e scheduler no mesmo container
- sem NAT Gateway

Escalar para mais de uma task exige separar o scheduler ou adicionar coordenacao distribuida.

### Pre-requisitos

- AWS CLI autenticado por SSO ou perfil administrativo para o primeiro bootstrap.
- Terraform `>= 1.6`.
- Docker.
- Repositorio GitHub com Actions habilitado.
- Permissao para criar S3, ECR, IAM, VPC, ALB, ECS e CloudWatch Logs.

### 1. Bootstrap

```bash
cd infrastructure/terraform/bootstrap
cp environments/dev.tfvars.example environments/dev.tfvars
```

Edite `environments/dev.tfvars`:

```text
terraform_state_bucket_name
github_owner
github_repository
github_branch
```

Se sua conta ja tem provider OIDC do GitHub, preencha `existing_github_oidc_provider_arn`.

```bash
terraform init
terraform fmt -check -recursive
terraform validate
terraform apply -var-file=environments/dev.tfvars
terraform output
```

Guarde:

```text
github_actions_role_arn
ecr_repository_url
terraform_state_bucket_name
```

### 2. Primeira imagem no ECR

```bash
AWS_REGION=sa-east-1
ECR_REPOSITORY=epi-forecast-api
ACCOUNT_ID=$(aws sts get-caller-identity --query Account --output text)
IMAGE_URI="$ACCOUNT_ID.dkr.ecr.$AWS_REGION.amazonaws.com/$ECR_REPOSITORY:sha-initial"

aws ecr get-login-password --region "$AWS_REGION" \
  | docker login --username AWS --password-stdin "$ACCOUNT_ID.dkr.ecr.$AWS_REGION.amazonaws.com"

docker build --platform linux/amd64 -t "$IMAGE_URI" .
docker push "$IMAGE_URI"
```

### 3. Application stack

```bash
cd infrastructure/terraform/application
cp environments/dev.tfvars.example environments/dev.tfvars
```

Edite:

```text
app_bucket_name
container_image
ecr_repository_name
certificate_arn, opcional
api_key_ssm_parameter_arn, opcional
```

```bash
terraform init
terraform fmt -check -recursive
terraform validate
terraform plan -var-file=environments/dev.tfvars
terraform apply -var-file=environments/dev.tfvars
terraform output
```

O ALB usa `/health` como health check. A URL publica aparece em `alb_dns_name`.

### 4. GitHub OIDC e variaveis

Configure GitHub Variables:

```text
AWS_ROLE_ARN
AWS_REGION
ECR_REPOSITORY
ECS_CLUSTER
ECS_SERVICE
ECS_TASK_DEFINITION
ECS_CONTAINER_NAME
```

Valores tipicos saem de `terraform output`.

Use GitHub Secrets apenas para segredos reais. A `API_KEY` da aplicacao deve ficar no SSM Parameter Store, e o ARN deve ser informado em `api_key_ssm_parameter_arn`.

### 5. CI/CD

Workflows:

- `ci.yml`: lint, testes, Docker build e Terraform validate.
- `terraform-plan.yml`: plan em PRs que alterem Terraform.
- `terraform-apply.yml`: apply manual por ambiente.
- `deploy.yml`: em push para `main`, testa, builda imagem `sha-${GITHUB_SHA}`, publica no ECR, registra nova task definition e atualiza ECS.

### Deploy posterior

Depois do primeiro setup, um merge em `main` executa o deploy automaticamente.

Para atualizar infra:

```bash
gh workflow run terraform-apply.yml -f environment=dev -f stack=application
```

### Logs

```bash
aws logs tail /ecs/epi-forecast-dev --follow --region sa-east-1
```

### Rollback

1. Identifique uma imagem anterior:

```bash
aws ecr describe-images \
  --repository-name epi-forecast-api \
  --query 'imageDetails[].imageTags[]' \
  --output table
```

2. Registre uma nova revision da task definition apontando para a imagem anterior, ou selecione uma revision anterior ainda existente.

3. Atualize o ECS Service:

```bash
aws ecs update-service \
  --cluster epi-forecast-prod \
  --service epi-forecast-prod \
  --task-definition epi-forecast-prod:REVISION

aws ecs wait services-stable \
  --cluster epi-forecast-prod \
  --services epi-forecast-prod
```

### Destruicao de dev

```bash
cd infrastructure/terraform/application
terraform destroy -var-file=environments/dev.tfvars
```

Cuidado: buckets S3 nao vazios podem bloquear a destruicao. Em producao, destruir remove infraestrutura e pode causar perda de dados se objetos forem apagados manualmente. Nao destrua o bucket de state remoto sem migrar ou arquivar o state.
