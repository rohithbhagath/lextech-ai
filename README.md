# LexTech Agentic RAG Assistant

A production-grade, state-of-the-art Agentic Retrieval-Augmented Generation (RAG) assistant for legal technology. The platform features parallel multi-strategy retrieval, LangGraph-driven self-correcting agent state machines, structured Claude 3.5 Sonnet integrations, PostgreSQL/ChromaDB/Elasticsearch storage layers, and a premium glassmorphic React dashboard with a built-in RAGAS evaluation framework.

---

## 1. System Architecture

The platform uses a decoupled frontend-backend architecture integrated with persistent storage, full observability instrumentation, and a multi-container local stack.

```mermaid
graph TD
    %% Clients
    User["Web Browser (React UI)"]
    
    %% Gateway
    Ingress["Kubernetes Ingress / Reverse Proxy"]
    
    %% Services
    API["FastAPI Backend App"]
    
    %% Storage
    DB[("PostgreSQL DB (Models/Traces)")]
    Chroma[("ChromaDB (Dense Vectors)")]
    ES[("Elasticsearch (Sparse Keywords)")]
    
    %% External APIs
    Claude["Anthropic Claude API"]
    OpenAI["OpenAI Embeddings API"]
    Langfuse["Langfuse Tracing"]
    
    %% Mappings
    User -->|HTTP / JSON| Ingress
    Ingress -->|Route: /| User
    Ingress -->|Route: /api| API
    
    API -->|Write: Logs, Queries, Feedback| DB
    API -->|Index/Search: Dense Vectors| Chroma
    API -->|Index/Search: Sparse Text| ES
    
    API -->|Generate: Embeddings| OpenAI
    API -->|Generate: Structured Answers| Claude
    API -->|Span Traces & Latency| Langfuse
```

---

## 2. Agentic Workflow (LangGraph)

The core agent loop runs inside a LangGraph State Machine, using self-correcting reflection loops to refine queries and eliminate hallucinations or contradictions.

```mermaid
graph TD
    Start([Start Query]) --> QA["QueryAnalyzerNode (Classifies Intent)"]
    QA --> RA["RouterAgentNode (Selects Strategies)"]
    RA --> RE["RetrievalExecutorNode (Parallel Search)"]
    RE --> CE{"ContextEvaluatorNode (Sufficient?)"}
    
    %% Context loop
    CE -->|No - Max 3 Retries| QR["Query Reformulation"]
    QR --> RE
    
    %% Answer Synthesis
    CE -->|Yes| AS["AnswerSynthesizerNode (Claude Synthesis)"]
    
    AS --> PP["PostProcessorNode (Audit Contradictions)"]
    
    %% Contradiction loop
    PP -->|Contradictions Detected| AS
    
    PP -->|No Contradictions| End([Compile & Return Response])
```

---

## 3. RAGAS Evaluation Framework

The system includes a built-in **RAGAS Evaluation Framework** to benchmark retrieval and generation performance using 100 diverse legal scenario test cases.

* **Faithfulness**: Measures if the answer is grounded solely in the retrieved context.
* **Context Recall**: Measures if all key ground truth facts are captured in the retrieved context.
* **Context Precision**: Evaluates if the most relevant chunks are ranked first.
* **Answer Relevance**: Evaluates if the response directly addresses the user's query.

### Dual-Mode Evaluator
1. **Offline Mode (Default)**: Uses Jaccard overlap, lexical parsing, and precision ratio metrics to compute scores instantaneously, enabling zero-cost local testing.
2. **Live RAGAS Mode**: Integrates the official `ragas` python package to run LLM-assisted evaluations using the OpenAI API.

---

## 4. Setup & Installation Guide

### Prerequisites
* Python 3.11+
* Node.js 20+
* Docker & Docker Compose

### Local Development Setup

1. **Clone the repository**:
   ```bash
   git clone https://github.com/your-username/lextech-agentic-rag-assistant.git
   cd lextech-agentic-rag-assistant
   ```

2. **Configure Environment Variables**:
   Copy `.env.example` to `.env` and configure your API keys:
   ```bash
   cp .env.example .env
   ```

3. **Install Dependencies (Local Venv Fallback)**:
   ```bash
   python3 -m venv .venv
   source .venv/bin/activate
   pip install -r requirements.txt
   ```

4. **Launch Multi-Container Local Stack**:
   Start PostgreSQL, Elasticsearch, ChromaDB, FastAPI Backend, and React Frontend:
   ```bash
   docker compose up --build
   ```
   * **React Frontend**: `http://localhost:3000`
   * **FastAPI Docs**: `http://localhost:8000/docs`
   * **Chroma DB**: `http://localhost:8000` (internal)
   * **Elasticsearch**: `http://localhost:9200`

5. **Run Database Migrations**:
   Run Alembic upgrades to construct relational tables in PostgreSQL:
   ```bash
   PYTHONPATH=. .venv/bin/alembic upgrade head
   ```

6. **Run Test Suite**:
   ```bash
   PYTHONPATH=. .venv/bin/pytest
   ```

---

## 5. API Documentation & Examples

### Authentication (Token Generation Helper)
For testing, you can issue signed JWT tokens for various testing roles.

**Request**:
```bash
curl -X POST http://localhost:8000/api/v1/auth/token \
  -H "Content-Type: application/json" \
  -d '{"role": "admin", "user_id": "d3b07384-d113-4efb-a5d6-ec25d3b07384"}'
```

**Response**:
```json
{
  "access_token": "eyJhbGciOiJIUzI1NiIsInR5cCI6IkpXVCJ9...",
  "token_type": "bearer",
  "user_id": "d3b07384-d113-4efb-a5d6-ec25d3b07384",
  "role": "admin"
}
```

### Submit Query (RAG Assistant Endpoint)

**Request**:
```bash
curl -X POST http://localhost:8000/api/v1/query \
  -H "Authorization: Bearer <your_jwt_token>" \
  -H "Content-Type: application/json" \
  -d '{"query_text": "What are the quorum requirements for Delaware corporate shareholder meetings?"}'
```

**Response**:
```json
{
  "query_id": "8c5c56df-df83-4903-8d63-b18361730076",
  "answer_text": "According to Delaware General Corporation Law Section 216, a quorum consists of a majority of the shares entitled to vote unless the certificate of incorporation or bylaws specify a different threshold, which can never be lower than one-third of the total voting shares.",
  "sources": [
    {
      "id": "e45a27bf-4e20-410a-b605-e3d8fcf52981",
      "answer_id": "fa2c65e8-468b-4b13-81be-8e0193bb9e3e",
      "chunk_id": "8c5c56df-df83-4903-8d63-b18361730076",
      "relevance_score": 0.95,
      "metadata": {
        "jurisdiction": "Delaware",
        "section_title": "Quorum Requirements",
        "authority_level": "Statute"
      },
      "created_at": "2026-06-02T18:12:09.210838Z"
    }
  ],
  "created_at": "2026-06-02T18:12:09.210000Z"
}
```

### Trigger RAGAS Evaluation Run

**Request**:
```bash
curl -X POST http://localhost:8000/api/v1/evaluation/run?force_offline=true \
  -H "Authorization: Bearer <your_jwt_token>"
```

**Response**:
```json
{
  "status": "queued",
  "message": "Evaluation task has been successfully scheduled."
}
```

---

## 6. Production Deployment Guide (Kubernetes)

Deployments map the stack to Kubernetes cluster nodes using files in `/k8s`.

### Steps to Deploy

1. **Configure Kubeconfig Context**:
   Ensure you are pointing to the target Kubernetes cluster:
   ```bash
   kubectl config current-context
   ```

2. **Apply Configuration Map & Secrets**:
   Create ConfigMaps and Secrets inside the cluster namespace:
   ```bash
   kubectl apply -f k8s/configmap.yaml
   kubectl apply -f k8s/secrets.yaml
   ```

3. **Deploy Databases & Storage**:
   ```bash
   kubectl apply -f k8s/db-deployment.yaml
   kubectl apply -f k8s/chroma-deployment.yaml
   kubectl apply -f k8s/elasticsearch-deployment.yaml
   ```

4. **Deploy Application Services**:
   ```bash
   kubectl apply -f k8s/backend-deployment.yaml
   kubectl apply -f k8s/frontend-deployment.yaml
   ```

5. **Deploy Ingress Resource**:
   Make sure you have an Ingress controller running (e.g., NGINX Ingress), then apply the configuration rules:
   ```bash
   kubectl apply -f k8s/ingress.yaml
   ```

6. **Validate Rollout Status**:
   ```bash
   kubectl rollout status deployment/backend
   kubectl rollout status deployment/frontend
   ```

---

## 7. Security Considerations

The system follows strict security standards to protect data and resources in production:

* **Non-Root Execution**: Both Backend and Frontend Dockerfiles run processes under designated non-root users (`appuser` / `nginx`) to restrict container breach vectors.
* **Role-Based Access Control (RBAC)**: Specific endpoints, such as document ingestion (`POST /ingest`), are guarded by permissions checkers that reject non-admin JWT payloads.
* **In-Memory Rate Limiting**: Features a sliding window rate limiter tracking host IP addresses to prevent brute-force attacks and resource exhaustion.
* **JWT Expiration**: JWT tokens generated for verification enforce a strict 24-hour expiration window.
* **SQL Injection Prevention**: All database interactions use SQLAlchemy 2.0's type-mapped, parameterized query objects.
