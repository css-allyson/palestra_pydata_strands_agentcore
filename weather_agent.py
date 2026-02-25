from bedrock_agentcore.runtime import BedrockAgentCoreApp
from strands import Agent
from strands.models import BedrockModel
from strands_tools import http_request

app = BedrockAgentCoreApp()


bedrock_model = BedrockModel(
    model_id="openai.gpt-oss-120b-1:0",
    region_name="us-west-2",
    temperature=0.3,
)

# Define um prompt de sistema focado em clima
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

@app.entrypoint
def invoke(payload, context):
    # Cria o agente dentro do entrypoint (padrão do AgentCore)
    agent = Agent(
        model=bedrock_model,
        system_prompt=WEATHER_SYSTEM_PROMPT,
        tools=[http_request]
    )
    
    # Obtém o prompt do payload
    prompt = payload.get("prompt", "Qual o clima hoje?")
    
    # Executa o agente
    result = agent(prompt)
    
    # Retorna resposta no formato esperado
    return {
        "response": result.message.get("content", [{}])[0].get("text", str(result))
    }

if __name__ == "__main__":
    app.run()