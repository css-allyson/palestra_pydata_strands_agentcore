## Palestra PyData: Strands + AWS AgentCore

Este projeto e um exemplo para uma palestra do PyData Natal/RN, demonstrando:

- Uso do framework Strands para construir um agente (exemplo em weather.py).
- Deploy do agente com AWS AgentCore.

## Requisitos

- Python 3.14+
- uv instalado
- AWS configurado (credenciais e perfil/variaveis de ambiente) para executar e fazer deploy

## Como rodar localmente

1) Crie o ambiente e instale as dependencias:

```bash
uv sync
```

2) Execute o exemplo do agente no strands:

```bash
uv run python weather.py
```

## Tool do AgentCore

Para usar o AgentCore, adicione o toolkit como tool no uv:

```bash
uv tool install bedrock-agentcore-starter-toolkit
```

## Deploy do agente

1) Configure o AgentCore apontando para o agente:

```bash
uv run agentcore configure -e weather_agent.py
```

2) Faça o deploy:

```bash
uv run agentcore deploy
```

## Interface Streamlit

O arquivo interface.py é uma interface em Streamlit para interagir com o agente ja deployado, consumindo o ARN.

1) Substitua o ARN no arquivo interface.py.

2) Rode a interface via uv:

```bash
uv run streamlit run interface.py
```
