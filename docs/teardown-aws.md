# Tutorial para Remover a Infraestrutura AWS

Este guia descreve como remover a infraestrutura criada para o projeto e reduzir o risco de custos residuais.

Use com cuidado. A destruição pode apagar infraestrutura, interromper a API e remover dados de buckets S3 se objetos forem apagados manualmente.

## 1. Ordem Correta de Remoção

Remova nesta ordem:

1. GitHub Actions ou bloqueio de novos deploys
2. Application Terraform
3. Imagens ECR, se necessário
4. Bootstrap Terraform
5. Verificações finais de custo

O stack `application` deve ser removido antes do `bootstrap`, porque a aplicação depende do ECR e da role criados no bootstrap.

## 2. Pré-requisitos

Na máquina de quem vai remover:

- AWS CLI autenticado na conta correta
- Terraform instalado
- Acesso ao repositório com os arquivos `.tfvars` usados no deploy
- Permissões AWS para destruir S3, ECR, IAM, VPC, ALB, ECS e CloudWatch Logs

Ative o profile correto:

```bash
export AWS_PROFILE=epi-forecast-dev
export AWS_REGION=sa-east-1
aws sts get-caller-identity
```

Confirme que a conta retornada e a conta AWS onde a infra foi criada.

## 3. Pausar Novos Deploys no GitHub

Antes de destruir a infra, evite que um push recrie ou atualize recursos.

Opções:

- Desabilitar temporariamente o workflow `Deploy` em GitHub Actions.
- Remover ou alterar as Environment variables `AWS_ROLE_ARN`, `ECS_CLUSTER`, `ECS_SERVICE`.
- Bloquear merges/pushes em `main` enquanto a remoção estiver em andamento.

## 4. Registrar Estado Atual

Capture os outputs atuais para auditoria:

```bash
cd /caminho/para/poc-epi-forecast/infrastructure/terraform/application
terraform output
```

Opcional:

```bash
aws ecs describe-services \
  --cluster epi-forecast-dev \
  --services epi-forecast-dev \
  --region sa-east-1

aws elbv2 describe-load-balancers --region sa-east-1
aws s3 ls
```

## 5. Esvaziar o Bucket S3 da Aplicação

Buckets S3 com objetos podem impedir `terraform destroy`.

Descubra o nome:

```bash
cd /caminho/para/poc-epi-forecast/infrastructure/terraform/application
APP_BUCKET_NAME=$(terraform output -raw app_bucket_name)
echo "$APP_BUCKET_NAME"
```

Se o bucket tiver versionamento, remova objetos e versões. Primeiro veja o conteúdo:

```bash
aws s3 ls "s3://${APP_BUCKET_NAME}" --recursive --region sa-east-1
```

Se os dados puderem ser descartados:

```bash
aws s3 rm "s3://${APP_BUCKET_NAME}" --recursive --region sa-east-1
```

Para buckets versionados, `aws s3 rm` pode não remover versões antigas e delete markers. Use este comando para apagar versões antigas:

```bash
python - <<'PY'
import json
import os
import subprocess

bucket = os.environ["APP_BUCKET_NAME"]
region = "sa-east-1"
versions = subprocess.check_output([
    "aws", "s3api", "list-object-versions",
    "--bucket", bucket,
    "--region", region,
    "--output", "json",
])
payload = json.loads(versions)
objects = [
    {"Key": item["Key"], "VersionId": item["VersionId"]}
    for item in payload.get("Versions", [])
]
if objects:
    subprocess.check_call([
        "aws", "s3api", "delete-objects",
        "--bucket", bucket,
        "--region", region,
        "--delete", json.dumps({"Objects": objects}),
    ])
else:
    print("Nenhuma versao antiga para apagar.")
PY
```

Remova delete markers, se existirem:

```bash
python - <<'PY'
import json
import os
import subprocess

bucket = os.environ["APP_BUCKET_NAME"]
region = "sa-east-1"
versions = subprocess.check_output([
    "aws", "s3api", "list-object-versions",
    "--bucket", bucket,
    "--region", region,
    "--output", "json",
])
payload = json.loads(versions)
objects = [
    {"Key": item["Key"], "VersionId": item["VersionId"]}
    for item in payload.get("DeleteMarkers", [])
]
if objects:
    subprocess.check_call([
        "aws", "s3api", "delete-objects",
        "--bucket", bucket,
        "--region", region,
        "--delete", json.dumps({"Objects": objects}),
    ])
else:
    print("Nenhum delete marker para apagar.")
PY
```

## 6. Destruir o Stack Application

```bash
cd /caminho/para/poc-epi-forecast/infrastructure/terraform/application
terraform init
terraform plan -destroy -var-file=environments/dev.tfvars
terraform destroy -var-file=environments/dev.tfvars
```

Digite `yes` quando o Terraform pedir confirmacao.

Esse comando remove:

- ECS service
- ECS task definition gerenciada pelo Terraform
- ECS cluster
- ALB
- target group
- security groups
- subnets
- route table
- internet gateway
- VPC
- CloudWatch Log Group
- IAM task roles/policies
- bucket S3 da aplicação, se estiver vazio

## 7. Verificar Recursos da Aplicação

Depois do destroy:

```bash
aws ecs list-clusters --region sa-east-1
aws elbv2 describe-load-balancers --region sa-east-1
aws logs describe-log-groups \
  --log-group-name-prefix "/ecs/epi-forecast" \
  --region sa-east-1
aws s3 ls | grep epi-forecast
```

Se algum recurso da aplicação ainda existir, verifique se ele foi criado manualmente ou por outro state.

## 8. Remover Imagens do ECR

O bootstrap criou o ECR. Antes de destruir o bootstrap, o repositório ECR precisa estar vazio.

Liste imagens:

```bash
aws ecr describe-images \
  --repository-name epi-forecast-api \
  --region sa-east-1 \
  --query 'imageDetails[].imageDigest' \
  --output text
```

Remova todas as imagens:

```bash
IMAGE_DIGESTS=$(aws ecr describe-images \
  --repository-name epi-forecast-api \
  --region sa-east-1 \
  --query 'imageDetails[].imageDigest' \
  --output text)

for DIGEST in $IMAGE_DIGESTS; do
  aws ecr batch-delete-image \
    --repository-name epi-forecast-api \
    --region sa-east-1 \
    --image-ids imageDigest="$DIGEST"
done
```

Se não houver imagens, a AWS pode retornar lista vazia; siga em frente.

## 9. Esvaziar o Bucket de Terraform State

O bucket de state também tem versionamento e pode impedir destroy.

Entre no bootstrap:

```bash
cd /caminho/para/poc-epi-forecast/infrastructure/terraform/bootstrap
TF_STATE_BUCKET_NAME=$(terraform output -raw terraform_state_bucket_name)
echo "$TF_STATE_BUCKET_NAME"
```

Antes de apagar state, confirme que você realmente não precisará mais desse ambiente.

Remova objetos atuais:

```bash
aws s3 rm "s3://${TF_STATE_BUCKET_NAME}" --recursive --region sa-east-1
```

Remova versões:

```bash
python - <<'PY'
import json
import os
import subprocess

bucket = os.environ["TF_STATE_BUCKET_NAME"]
region = "sa-east-1"
versions = subprocess.check_output([
    "aws", "s3api", "list-object-versions",
    "--bucket", bucket,
    "--region", region,
    "--output", "json",
])
payload = json.loads(versions)
objects = [
    {"Key": item["Key"], "VersionId": item["VersionId"]}
    for item in payload.get("Versions", [])
]
if objects:
    subprocess.check_call([
        "aws", "s3api", "delete-objects",
        "--bucket", bucket,
        "--region", region,
        "--delete", json.dumps({"Objects": objects}),
    ])
else:
    print("Nenhuma versao antiga para apagar.")
PY
```

Remova delete markers:

```bash
python - <<'PY'
import json
import os
import subprocess

bucket = os.environ["TF_STATE_BUCKET_NAME"]
region = "sa-east-1"
versions = subprocess.check_output([
    "aws", "s3api", "list-object-versions",
    "--bucket", bucket,
    "--region", region,
    "--output", "json",
])
payload = json.loads(versions)
objects = [
    {"Key": item["Key"], "VersionId": item["VersionId"]}
    for item in payload.get("DeleteMarkers", [])
]
if objects:
    subprocess.check_call([
        "aws", "s3api", "delete-objects",
        "--bucket", bucket,
        "--region", region,
        "--delete", json.dumps({"Objects": objects}),
    ])
else:
    print("Nenhum delete marker para apagar.")
PY
```

## 10. Destruir o Stack Bootstrap

```bash
cd /caminho/para/poc-epi-forecast/infrastructure/terraform/bootstrap
terraform init
terraform plan -destroy -var-file=environments/dev.tfvars
terraform destroy -var-file=environments/dev.tfvars
```

Digite `yes`.

Esse comando remove:

- ECR repository vazio
- IAM role do GitHub Actions
- IAM policies/attachments
- GitHub OIDC provider, se foi criado por este stack
- bucket de Terraform state, se estiver vazio

Importante: se a conta AWS já tinha um provider OIDC compartilhado e ele foi informado por `existing_github_oidc_provider_arn`, este stack não deve removê-lo.

## 11. Limpar GitHub Actions

No GitHub:

```text
Repository -> Settings -> Environments -> prod
```

Remova as Environment variables:

```text
AWS_ROLE_ARN
AWS_REGION
ECR_REPOSITORY
ECS_CLUSTER
ECS_SERVICE
ECS_TASK_DEFINITION
ECS_CONTAINER_NAME
```

Opcional:

- Desabilitar o workflow `Deploy`
- Remover o environment `prod`
- Arquivar o repositório, se o projeto acabou

## 12. Verificação Final de Custos

No console AWS, confira:

- S3: buckets `epi-forecast` ou similares
- ECR: repositório `epi-forecast-api`
- ECS: clusters e services
- EC2:
  - Load Balancers
  - Target Groups
  - VPCs
  - Subnets
  - Security Groups
  - Internet Gateways
- CloudWatch Logs: log groups `/ecs/epi-forecast-*`
- IAM:
  - roles `epi-forecast-*`
  - policies `epi-forecast-*`

Também rode:

```bash
aws resourcegroupstaggingapi get-resources \
  --region sa-east-1 \
  --tag-filters Key=Project,Values=epi-forecast
```

Se retornar recursos, revise e remova o que restar.

## 13. Problemas Comuns

### BucketNotEmpty

Esvazie objetos, versões e delete markers do bucket. Veja as seções de S3 acima.

### RepositoryNotEmptyException no ECR

Apague todas as imagens do repositório ECR antes de destruir o bootstrap.

### DependencyViolation em VPC ou Security Group

Aguarde alguns minutos e rode `terraform destroy` novamente. ALB, ENIs de ECS e target groups podem demorar para liberar dependências.

### Terraform perdeu o state

Não apague o bucket de state antes de destruir a infraestrutura. Se o state foi perdido, será necessário importar recursos ou removê-los manualmente no console/AWS CLI.

## 14. Confirmacao de Ambiente Sem Custos Principais

Ao final, estes comandos não devem listar recursos do projeto:

```bash
aws ecs list-clusters --region sa-east-1
aws ecr describe-repositories --region sa-east-1
aws logs describe-log-groups --log-group-name-prefix "/ecs/epi-forecast" --region sa-east-1
aws s3 ls | grep epi-forecast
aws elbv2 describe-load-balancers --region sa-east-1
```

Se algum recurso aparecer, confirme se pertence a outro ambiente antes de apagar.
