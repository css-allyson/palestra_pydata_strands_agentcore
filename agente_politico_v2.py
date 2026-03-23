from strands import Agent, tool
from strands.models import BedrockModel
from strands_tools import http_request
import boto3
import os
from collections import defaultdict
import json
from botocore.config import Config

# ============================================================
# MODELO
# ============================================================

session = boto3.Session(
    region_name=os.getenv("REGION") or os.getenv("AWS_DEFAULT_REGION") or "us-west-2"
)

bedrock_client = session.client(
    "bedrock-runtime",
    region_name="us-west-2",
    config=Config(retries={"max_attempts": 10, "mode": "standard"}),
)

bedrock_model = BedrockModel(
    model_id="openai.gpt-oss-120b-1:0",
    region_name="us-west-2",
    temperature=0.3,
)

# ============================================================
# TOOL CUSTOMIZADA
# ============================================================

@tool
def resumir_gastos(despesas_json: str) -> str:
    """
    Recebe uma lista de despesas parlamentares em formato JSON e retorna
    um resumo formatado com total gasto por categoria, ordenado do maior
    para o menor, incluindo percentual de cada categoria no total.

    Args:
        despesas_json: String JSON com lista de despesas da API da Câmara.
                       Cada despesa deve ter os campos 'tipoDespesa' e 'valorDocumento'.

    Returns:
        Resumo formatado em texto com totais por categoria e percentuais.
    """
    try:
        despesas = json.loads(despesas_json)
    except json.JSONDecodeError:
        return "Erro: JSON inválido. Verifique o formato dos dados enviados."

    if not despesas:
        return "Nenhuma despesa encontrada para resumir."

    totais = defaultdict(float)
    contagens = defaultdict(int)

    for despesa in despesas:
        categoria = despesa.get("tipoDespesa", "SEM CATEGORIA")
        valor = float(despesa.get("valorDocumento", 0) or 0)
        totais[categoria] += valor
        contagens[categoria] += 1

    total_geral = sum(totais.values())

    if total_geral == 0:
        return "Total geral zerado — nenhum valor encontrado nas despesas."

    categorias_ordenadas = sorted(totais.items(), key=lambda x: x[1], reverse=True)

    linhas = ["📊 RESUMO DE GASTOS POR CATEGORIA", "=" * 45]
    for categoria, total in categorias_ordenadas:
        percentual = (total / total_geral) * 100
        qtd = contagens[categoria]
        linhas.append(
            f"  {categoria}\n"
            f"    Total: R$ {total:,.2f}  |  {percentual:.1f}%  |  {qtd} nota(s)"
        )

    linhas += [
        "=" * 45,
        f"  TOTAL GERAL: R$ {total_geral:,.2f}",
        f"  CATEGORIAS:  {len(totais)}",
        f"  NOTAS:       {sum(contagens.values())}",
    ]

    return "\n".join(linhas)


# ============================================================
# CONFIGURAÇÃO DO AGENTE
# ============================================================

SYSTEM_PROMPT = """Você é um assistente de transparência política.

## Endpoints da API da Câmara (base: https://dadosabertos.camara.leg.br/api/v2)
- Buscar deputado: GET /deputados?nome={nome}
- Detalhes:        GET /deputados/{id}
- Despesas:        GET /deputados/{id}/despesas?ano={ano}&mes={mes}&itens=100

Após buscar as despesas na API, use sempre a ferramenta resumir_gastos
passando a lista de despesas como JSON para gerar um resumo por categoria.

Apresente valores em R$ com duas casas decimais.
"""

agente = Agent(
    system_prompt=SYSTEM_PROMPT,
    tools=[http_request, resumir_gastos],
)


# ============================================================
# LOOP DE INTERAÇÃO
# ============================================================

print("=" * 60)
print("  Assistente de Transparência Política")
print("  Digite 'sair' para encerrar")
print("=" * 60)

while True:
    try:
        pergunta = input("\nVocê: ").strip()
    except (EOFError, KeyboardInterrupt):
        print("\nEncerrando...")
        break

    if not pergunta:
        continue

    if pergunta.lower() == "sair":
        print("Encerrando...")
        break

    agente(pergunta)