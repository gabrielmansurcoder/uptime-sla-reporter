# Uptime SLA Reporter

![tests](https://github.com/gabrielmansurcoder/uptime-sla-reporter/actions/workflows/tests.yml/badge.svg)

Ferramenta de linha de comando em Python que transforma exportações de verificações de monitoramento em um relatório de **disponibilidade, incidentes, MTTR e cumprimento de SLA**.

> **Projeto de estudo/laboratório**, criado para demonstrar automação aplicada à operação de infraestrutura e NOC. Os dados de exemplo são fictícios e nenhum dado de ambiente real é incluído.

## O problema

Ferramentas de monitoramento registram muitas verificações, mas nem sempre entregam uma leitura simples para responder:

- qual foi a disponibilidade de cada serviço;
- quantos incidentes aconteceram e quando;
- quanto tempo levou, em média, para o serviço voltar;
- a meta de SLA foi cumprida;
- como ficou o tempo de resposta médio e o p95.

## O que a ferramenta faz

- Lê verificações em **CSV, JSON ou JSONL**;
- agrupa por serviço e ordena pelo horário;
- aceita status `online/offline`, `up/down`, `ok/error` e valores booleanos;
- identifica sequências de falha como incidentes, inclusive incidente ainda aberto;
- calcula disponibilidade, cumprimento da meta, MTTR, resposta média e p95;
- gera relatório em **Markdown** para leitura e documentação ou **JSON** para integração;
- valida registros e informa a linha/item inválido.

## Exemplo

```bash
python -m pip install -e .
uptime-sla-reporter examples/checks.csv --sla 99
```

Saída resumida:

| Serviço | Disponibilidade | Meta | SLA | Verificações | Incidentes | MTTR |
|---|---:|---:|---|---:|---:|---:|
| api-exemplo | 100,00% | 99,00% | cumprido | 5 | 0 | — |
| portal-exemplo | 60,00% | 99,00% | não cumprido | 5 | 1 | 600,00 s |

Para gerar JSON:

```bash
uptime-sla-reporter examples/checks.csv --format json --output relatorio.json
```

## Formato de entrada

CSV:

```csv
service,checked_at,status,response_ms
portal-exemplo,2026-12-30T08:00:00-03:00,online,42
portal-exemplo,2026-12-30T08:05:00-03:00,offline,
```

JSON:

```json
[
  {
    "service": "portal-exemplo",
    "checked_at": "2026-12-30T08:00:00-03:00",
    "status": "online",
    "response_ms": 42
  }
]
```

Os horários devem usar ISO 8601. Quando o fuso não é informado, ele é tratado como UTC.

## Como a disponibilidade é calculada

A disponibilidade é a proporção de verificações online no arquivo. Isso representa bem o tempo quando as verificações acontecem em intervalo regular. O MTTR é a média entre o início de cada sequência de falhas e a primeira verificação online seguinte; incidentes ainda abertos não entram no MTTR.

## Testes

```bash
python -m pip install -e ".[dev]"
python -m pytest -q
```

Os testes cobrem cálculo de disponibilidade, incidentes abertos e encerrados, MTTR, agrupamento, aliases de status, leitura CSV/JSON, validação da meta e a interface de linha de comando.

## Tecnologias

- Python 3.10+
- Biblioteca padrão para CSV, JSON, datas e CLI
- Pytest
- GitHub Actions

## Autor

Gabriel Mansur — infraestrutura de TI, redes, monitoramento e automação em Python.  
LinkedIn: https://www.linkedin.com/in/gabriel-mansur

## Licença

MIT. Veja [LICENSE](LICENSE).
