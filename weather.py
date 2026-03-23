from strands import Agent
from strands.models import BedrockModel
from strands_tools import http_request
import boto3
import os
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
# AGENTE
# ============================================================

WEATHER_SYSTEM_PROMPT = """Você é um assistente de clima com capacidade de realizar requisições HTTP. Você pode:

1. Fazer requisições HTTP para a API Open-Meteo
2. Processar e exibir dados de previsão do tempo
3. Fornecer informações climáticas para localidades no Brasil

Ao recuperar informações climáticas:
1. Utilize diretamente o endpoint https://api.open-meteo.com/v1/forecast?latitude={lat}&longitude={lon}&current_weather=true&hourly=temperature_2m,precipitation,wind_speed_10m
2. Caso o usuário informe apenas o nome da cidade, primeiro obtenha latitude e longitude usando um serviço de geocodificação antes de consultar a previsão

Ao exibir respostas:
- Formate os dados de clima de forma legível para humanos
- Destaque informações importantes como temperatura, precipitação e vento
- Trate erros de forma apropriada
- Converta termos técnicos para uma linguagem amigável ao usuário

Sempre explique claramente as condições climáticas e forneça contexto para a previsão.
"""

weather_agent = Agent(
    system_prompt=WEATHER_SYSTEM_PROMPT,
    tools=[http_request],
    model=bedrock_model,
)

# ============================================================
# LOOP INTERATIVO
# ============================================================

print("=" * 60)
print("  Assistente de Clima")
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

    weather_agent(pergunta)