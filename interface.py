import json
import uuid
from typing import Any

import boto3
import streamlit as st

# ARN do agente de clima
RUNTIME_ARN = "Insira o ARN do seu agente aqui"
REGION = "us-west-2"


@st.cache_resource
def get_bedrock_client(region: str) -> Any:
    """Create and cache the Bedrock AgentCore client."""
    return boto3.client("bedrock-agentcore", region_name=region)


def invoke_agent(client: Any, session_id: str, prompt: str) -> str:
    """Invoke the weather agent and return formatted response."""

    payload = json.dumps({
        "prompt": prompt,
        "config_id": "weather-config",
        "config_name": "Weather Chat"
    })

    response = client.invoke_agent_runtime(
        agentRuntimeArn=RUNTIME_ARN,
        runtimeSessionId=session_id,
        payload=payload,
    )

    if "response" not in response:
        return "Erro: resposta vazia da AWS."

    raw_body = response["response"].read()
    parsed = json.loads(raw_body)

    if not isinstance(parsed, dict):
        return "Erro: resposta inválida."

    return parsed.get("response", "Erro: chave 'response' não encontrada.")


def initialize_session_state() -> None:
    """Initialize session state."""
    if "session_id" not in st.session_state:
        st.session_state.session_id = f"weather_session_{uuid.uuid4()}"
    if "messages" not in st.session_state:
        st.session_state.messages = []


def main() -> None:
    st.set_page_config(page_title="Weather Agent", page_icon="🌤️")
    
    st.title("🌤️ Weather Agent (Open-Meteo + AgentCore)")
    st.caption("Consulte o clima de qualquer cidade brasileira")

    initialize_session_state()
    client = get_bedrock_client(REGION)

    # Histórico
    for msg in st.session_state.messages:
        with st.chat_message(msg["role"]):
            st.markdown(msg["content"])

    # Input do usuário
    user_input = st.chat_input("Ex: Como está o clima em Natal hoje?")

    if not user_input:
        return

    # Mensagem do usuário
    st.session_state.messages.append({"role": "user", "content": user_input})
    with st.chat_message("user"):
        st.markdown(user_input)

    # Resposta do agente
    with st.chat_message("assistant"):
        with st.spinner("Consultando clima... 🌦️"):
            agent_message = invoke_agent(
                client,
                st.session_state.session_id,
                user_input
            )

        st.markdown(agent_message)

    st.session_state.messages.append({"role": "assistant", "content": agent_message})


if __name__ == "__main__":
    main()