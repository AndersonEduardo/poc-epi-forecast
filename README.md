# Epidemiological Forecast API

API V1 de forecast epidemiológico com FastAPI, upload assíncrono de datasets, scheduler em processo único, storage local ou Amazon S3, Docker, Terraform e GitHub Actions para deploy em Amazon ECS Fargate.

Este repositório nasceu como uma prova de conceito local e já contém os artefatos necessários para implantação em uma conta AWS própria.

## Documentação Principal

- [Tutorial de uso e deploy na AWS](docs/deploy-aws.md)
- [Tutorial para remover a infraestrutura AWS](docs/teardown-aws.md)

Use os documentos acima para entregar o projeto a outro time, subir a aplicação em uma nova conta AWS, operar o deploy via GitHub Actions ou destruir a infraestrutura para evitar custos.

## Arquitetura

```text
GitHub Actions -> Amazon ECR -> ECS Fargate -> S3 privado
                                      |
                                      v
                              Application Load Balancer
```

Características da V1:

- FastAPI e APScheduler rodam no mesmo container.
- ECS Fargate roda com `desired_count = 1`.
- Uvicorn usa um único worker.
- O storage pode ser local ou S3, selecionado por variável de ambiente.
- O bucket S3 da aplicação é privado.
- A task ECS usa IAM Role, sem credenciais AWS hardcoded.
- O ALB usa `/health` como health check.
- GitHub Actions autentica na AWS via OIDC.

Escalar para mais de uma task exige separar o scheduler ou adicionar coordenação distribuída.

## Desenvolvimento Local

Pré-requisitos locais:

- Python 3.12
- `uv`
- Docker, opcional para execução em container

Instale dependências e rode os testes:

```bash
uv sync --extra dev
uv run pytest
uv run ruff check .
```

Suba a API local:

```bash
uv run uvicorn app.main:app --reload
```

A API fica disponível em:

```text
http://127.0.0.1:8000
```

Teste:

```bash
curl http://127.0.0.1:8000/health
curl http://127.0.0.1:8000/ready
```

## Configuração

Copie o exemplo de ambiente se quiser customizar a execução local:

```bash
cp .env.example .env
```

Principais variáveis:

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

Quando `API_KEY` estiver preenchida, envie `X-API-Key` nas rotas protegidas. `/health` permanece público.

### Storage Local

```text
STORAGE_BACKEND=local
LOCAL_STORAGE_PATH=.local_storage
```

### Storage S3

```text
STORAGE_BACKEND=s3
AWS_REGION=sa-east-1
S3_BUCKET_NAME=nome-do-bucket
```

Localmente, o `boto3` usa a cadeia padrão de credenciais da AWS CLI. Em ECS, ele usa automaticamente a ECS Task Role.

## Fluxo da API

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

A resposta retorna `202 Accepted` com `dataset_id` e `job_id`. O scheduler busca jobs `pending`, carrega os artefatos do modelo N-BEATS, executa a inferência multissérie e salva a previsão.

Consultar status:

```bash
curl http://127.0.0.1:8000/jobs/{job_id}
```

Consultar previsão:

```bash
curl http://127.0.0.1:8000/predictions/{prediction_id}
curl http://127.0.0.1:8000/predictions/latest
```

## Contrato do CSV

O CSV precisa da coluna temporal `data` e das colunas multissérie da região Norte:

```csv
data,RO,AC,AM,RR,PA,AP,TO
2026-01,1.0,2.0,3.0,4.0,5.0,6.0,7.0
2026-02,1.2,2.2,3.2,4.2,5.2,6.2,7.2
```

`data` deve ser uma data ou período mensal parseável, como `YYYY-MM` ou `YYYY-MM-DD`. As colunas `RO`, `AC`, `AM`, `RR`, `PA`, `AP` e `TO` devem ser numéricas.

## Inferência Local

```bash
uv run python scripts/local_inference.py --input tests/fixtures/reference_input.csv
```

A inferência local carrega `model.pt`, `scaler.pkl` e metadados a partir do storage configurado. Antes de executá-la, publique os artefatos pelo notebook em `notebooks/train.ipynb` ou coloque os artefatos equivalentes no storage local/S3 configurado.

## Docker

```bash
docker build --platform linux/amd64 -t epi-forecast-api .
docker run -p 8000:8000 epi-forecast-api
```

Ou com Compose:

```bash
cp .env.example .env
docker compose up --build
```

O container usa um único worker Uvicorn para evitar múltiplas instâncias do scheduler.

## Estrutura

- `app/api`: rotas FastAPI.
- `app/scheduler`: APScheduler e processamento de jobs.
- `app/model`: pré-processamento e baseline de inferência plugável.
- `app/services`: storage local/S3, metadados e previsões.
- `tests`: testes unitários, API e storage.
- `infrastructure/terraform/bootstrap`: bucket de state, ECR e OIDC GitHub.
- `infrastructure/terraform/application`: S3, ECS Fargate, ALB, IAM, VPC e CloudWatch.
- `.github/workflows`: CI, Terraform plan/apply e deploy.
- `docs`: guias operacionais de deploy e remoção de infraestrutura.

## CI/CD

Workflows disponíveis:

- `ci.yml`: lint, testes, build Docker e validação Terraform.
- `terraform-plan.yml`: plano Terraform em pull requests que alteram infraestrutura.
- `terraform-apply.yml`: aplicação manual de Terraform por ambiente.
- `deploy.yml`: em push para `main`, roda testes, cria imagem `sha-${GITHUB_SHA}`, publica no ECR, registra nova task definition e atualiza o ECS Service.

Para configurar o CI/CD em outra conta AWS, siga [docs/deploy-aws.md](docs/deploy-aws.md).

## Remoção da Infraestrutura

Para destruir os recursos AWS e evitar custos residuais, siga [docs/teardown-aws.md](docs/teardown-aws.md).

Não apague manualmente o bucket de state antes de destruir os stacks Terraform.
