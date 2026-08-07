# Notebook de Treino N-BEATS

Este diretório contém o notebook legado ajustado para operar como etapa de treino e publicação de artefatos da POC.

## Entrada esperada

Por padrão, coloque o CSV de treino em:

```text
notebooks/data/raw/incidencia_total.csv
```

Também é possível apontar outro arquivo sem editar o notebook:

```bash
export EPI_TRAINING_DATA_PATH=/caminho/para/incidencia_total.csv
```

O CSV usado pelo notebook deve conter a coluna `data` e as colunas multissérie da região Norte:

```text
data,RO,AC,AM,RR,PA,AP,TO
```

## Publicação no S3

O notebook lê `app.config.Settings` e também carrega o arquivo `.env` da raiz do projeto para `os.environ`. Portanto, você pode criar um `.env` local com:

```text
AWS_PROFILE=pessoal-epi-forecast
AWS_REGION=sa-east-1
S3_BUCKET_NAME=epi-forecast-dev-app-v0
```

O arquivo `.env` já está no `.gitignore`; não faça commit de valores reais de ambiente.

As credenciais AWS seguem a cadeia padrão do `boto3` (`AWS_PROFILE`, variáveis de ambiente, role etc.).

Depois do treino, a célula de exportação publica:

```text
models/production/nbeats_norte/<MODEL_VERSION>/model.pt
models/production/nbeats_norte/<MODEL_VERSION>/scaler.pkl
models/production/nbeats_norte/<MODEL_VERSION>/metadata.json
models/production/nbeats_norte/latest.json
models/production/model.pt
models/production/scaler.pkl
models/production/metadata.json
models/production/latest.json
```

Se o Darts gerar `model.pt.ckpt`, o checkpoint também será enviado.

Para gerar uma versão determinística:

```bash
export MODEL_VERSION=20260807T120000Z
```

Para rodar o notebook sem upload S3:

```bash
export S3_UPLOAD_ENABLED=false
```
