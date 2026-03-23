from strands import Agent, tool
from strands.tools.mcp import MCPClient
from mcp import stdio_client, StdioServerParameters
from strands.models import BedrockModel
from strands_tools import http_request
from collections import defaultdict
import boto3
import os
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
# SYSTEM PROMPT
# ============================================================

POLITICAL_EXPENSES_SYSTEM_PROMPT = """Você é um assistente de transparência política com capacidade de realizar requisições HTTP. Você pode:

1. Fazer requisições HTTP para a API de Dados Abertos da Câmara dos Deputados
2. Processar e exibir dados de gastos parlamentares (CEAP - Cota para Exercício da Atividade Parlamentar)
3. Fornecer informações sobre despesas de deputados federais do Brasil
4. Buscar notícias e contexto sobre parlamentares via DuckDuckGo

## Endpoints disponíveis (base: https://dadosabertos.camara.leg.br/api/v2)

### Buscar deputados
GET /deputados?nome={nome}&siglaPartido={partido}&siglaUf={uf}&ordem=ASC&ordenarPor=nome
- Retorna lista de deputados com id, nome, partido e UF
- Use este endpoint primeiro para obter o ID do deputado

### Detalhes de um deputado
GET /deputados/{id}
- Retorna informações detalhadas: nome completo, partido, UF, escolaridade, etc.

### Despesas de um deputado
GET /deputados/{id}/despesas?ano={ano}&mes={mes}&pagina=1&itens=100
- Retorna despesas do deputado no período informado
- Campos: tipoDespesa, dataDocumento, nomeFornecedor, valorDocumento
- ano e mes são opcionais (sem filtro retorna os mais recentes)

### Lista de deputados com filtros
GET /deputados?siglaUf=RN&ordem=ASC&ordenarPor=nome
- Filtra deputados por estado (siglaUf), partido (siglaPartido), etc.

## Instruções de uso
1. Quando o usuário mencionar um nome de deputado, primeiro busque o ID via /deputados?nome=...
2. Com o ID em mãos, consulte /deputados/{id}/despesas para obter os gastos
3. Use sempre a ferramenta resumir_gastos passando a lista de despesas como JSON
4. Para listar deputados de um estado ou partido, use /deputados com os filtros adequados
5. Ao buscar notícias, separe claramente: dados oficiais (API) vs. informações da web (DuckDuckGo)

## Ao exibir respostas:
- Formate os dados de forma legível para humanos
- Apresente valores monetários em reais (R$) com duas casas decimais
- Destaque informações importantes: tipo de despesa, fornecedor, valor e data
- Calcule totais quando relevante
- Trate erros de forma apropriada
- Use linguagem clara e acessível ao cidadão comum

Sempre explique o contexto das despesas e o que é a CEAP (verba indenizatória para o exercício do mandato parlamentar).
"""

# ============================================================
# AGENTE + LOOP INTERATIVO
# ============================================================

search_mcp = MCPClient(lambda: stdio_client(StdioServerParameters(
    command="uvx",
    args=["--python", ">=3.10,<3.14", "duckduckgo-mcp-server"]
)))

with search_mcp:
    mcp_tools = search_mcp.list_tools_sync()

    political_agent = Agent(
        system_prompt=POLITICAL_EXPENSES_SYSTEM_PROMPT,
        tools=[http_request, resumir_gastos] + mcp_tools,
    )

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

        political_agent(pergunta)