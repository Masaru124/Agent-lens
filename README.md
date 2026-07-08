# AgentLens

AgentLens is "Chrome DevTools for AI Agents" — a framework-agnostic, self-hosted, open-source observability and debugging tool for AI agents. It renders agent reasoning as an interactive directed graph (agent → tool → LLM → retriever) and works with any framework (LangChain, CrewAI, AutoGen, raw OpenAI/Anthropic calls).

## Tech Stack

- **Backend:** Python 3.11+ / FastAPI
- **Trace storage:** ClickHouse
- **Config storage:** SQLite
- **Queue:** Redis
- **Frontend:** React + Vite + TypeScript (with D3.js + dagre for graph visualization)

## Getting Started (60-Second Quickstart)

```bash
# Clone the repository
git clone https://github.com/your-github-username/agentlens.git
cd agentlens

# Start the observability stack
docker compose up -d
```

Open `http://localhost:8341` in your browser to view the dashboard.

Install the Python SDK:
```bash
pip install agentlens
```

Instrument your code:
```python
import agentlens

agentlens.init(api_key="al_pk_default_key", host="http://localhost:8340", project="default")

@agentlens.trace(name="customer_support")
def handle_query(user_id: str, query: str):
    # Your agent code here
    pass
```

## License

Apache 2.0
