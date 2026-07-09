# AgentLens Observability Platform

AgentLens is a framework-agnostic, self-hosted AI agent observability and evaluation platform. It helps developer teams trace complex nested LLM pipelines, diagnose failing steps in seconds, monitor costs, and track conversational drift over time.

---

## 🏛 Platform Architecture

```mermaid
graph TD
    subgraph Host Application (Python SDK / OTel)
        App[Agent Application] -->|@trace / @span| SDK[AgentLens SDK]
        SDK -->|Queue / Non-blocking| Client[Batch Exporter]
      
        subgraph Native Auto-Patching
            SDK -->|Monkey-Patch| OpenAI[OpenAI SDK]
            SDK -->|Monkey-Patch| Anthropic[Anthropic SDK]
            SDK -->|Monkey-Patch| Gemini[Google GenAI SDK]
        end
    end

    subgraph AgentLens Server (Docker Compose Stack)
        Client -->|POST /api/v1/traces| Ingestion[FastAPI Server]
        OTelCollector[OTel Collector / SDK] -->|POST /api/v1/otlp/v1/traces| Ingestion
        
        Ingestion -->|SQLite Projects Auth| SQL[(SQLite DB)]
        Ingestion -->|Enqueue| Redis[(Redis Buffer Queue)]
        
        Worker[Background Worker] -->|Dequeue & Enrich| Redis
        Worker -->|Write batch| CH[(ClickHouse DB)]
        Worker -->|Write large payloads| BS[(Local Blob Store)]
        
        Ingestion -->|WebSocket Feed| UI[React UI Dashboard]
    end
```

---

## 🚀 Getting Started

### 1. Boot up the services
Ensure Docker and Compose are installed, then spin up the infrastructure stack:
```bash
docker compose up -d
```
This launches:
* **React UI Dashboard** at [http://localhost:8341](http://localhost:8341)
* **FastAPI Server** at [http://localhost:8340](http://localhost:8340)
* **ClickHouse OLAP Database** (ports `8123`/`9000`)
* **Redis Ingestion Buffer Queue** (port `6379`)

### 2. Install the SDK
Install the Python SDK into your project environment:
```bash
pip install ./sdk
```

### 3. Instrument Your Agent Code
Initialize the SDK and decorate your functions. If you are using OpenAI, Anthropic, or Google GenerativeAI clients, they are auto-patched with zero call-site modifications needed:

```python
import agentlens_sdk as sdk
from agentlens_sdk import trace, span, SpanKind

# Initialize AgentLens
sdk.init(
    api_key="al_pk_default_key",
    host="http://localhost:8340",
    project="project_default",
    auto_instrument=["openai", "anthropic", "gemini"]
)

@trace(name="customer_support")
def handle_query(user_id, query):
    docs = retrieve_context(query)
    answer = call_llm(query, docs)
    return answer

@span(name="knowledge_retrieval", kind=SpanKind.RETRIEVER)
def retrieve_context(query):
    # Context retrieval logic...
    return ["AgentLens supports native OTLP mapping."]

@span(name="chat_generation", kind=SpanKind.LLM)
def call_llm(query, context):
    # Auto-patching captures inputs, outputs, models, tokens, and costs
    import openai
    client = openai.OpenAI()
    return client.chat.completions.create(
        model="gpt-4o",
        messages=[{"role": "user", "content": query}]
    )
```

---

## 🔎 Developer Experience

### What Happens When Your Agent Runs
Every execution triggers a **trace** consisting of nested **spans**:
* Spans track orchestration tasks, retrievals, tools, and LLM calls.
* Prompt inputs, generated outputs, latency, token counts, and cost are captured.
* Telemetry is asynchronously batched and shipped via a background thread. It will never block or delay host execution.

### What the Developer Sees
Land on a **premium glassmorphic dashboard** displaying:
* Aggregated metrics (Total Traces, Costs, Latency P50/P90/P99, Failure rates).
* Time-series charts tracking model consumption and daily error rates.
* A live-updating trace log powered by WebSockets.

Clicking any trace loads the **Visual Spans Execution Tree**. The entire execution flow is mapped out: `Agent ➔ Retriever ➔ LLM ➔ Tool ➔ LLM`. Failed nodes are highlighted in red. Clicking nodes opens a drawer showing inputs/outputs, model configurations, and feedback metrics.

---

## 🛠 Product Roadmap & High Availability

### 1. The Complete Debugging Loop (Phase 2 & 2.5)
* **Trace Replay**: Re-run failing runs step-by-step using frozen inputs, letting developers tweak prompts mid-run to test fixes.
* **Regression Tests**: Convert any trace failure into a permanent regression test case with a single click.
* **LLM-as-Judge Evals**: Automate output scoring (faithfulness, hallucination, tone) rolling up directly into dashboard metrics.
* **Anomaly Alerting**: Receive webhook notifications if error rates spike or model cost doubles.

### 2. Production HA & Teams
* **TypeScript SDK**: Equal-parity package for Node.js and Vercel AI projects.
* **Helm Charts**: Orchestration manifests for running ClickHouse clusters and Redis queues with high availability on Kubernetes.
* **Multi-tenant RBAC**: Team access control lists, roles, and project boundaries.

---

## 🔌 API Summary Reference

| Method | Endpoint | Description |
|---|---|---|
| `POST` | `/api/v1/traces` | Batch ingestion (SDK) |
| `POST` | `/api/v1/otlp/v1/traces` | OpenTelemetry OTLP receiver endpoint |
| `POST` | `/api/v1/traces/{trace_id}/feedback` | Record user satisfaction evaluations |
| `GET` | `/api/v1/traces` | Filterable, paginated trace list |
| `GET` | `/api/v1/traces/{trace_id}` | Detailed trace payload with nested spans |
| `GET` | `/api/v1/traces/{trace_id}/graph` | Graph layout representation for UI rendering |
| `GET` | `/api/v1/analytics/overview` | Aggregated cost, tokens, and latency overview |
| `GET` | `/api/v1/analytics/cost-by-model` | Summary breakdown of LLM model costs |
| `GET` | `/api/v1/analytics/latency-distribution` | Quantile latency markers (P50/P90/P99) |
| `GET` | `/api/v1/analytics/error-rate` | Daily failure-rate time-series aggregates |
