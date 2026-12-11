# AI Support Copilot — System Architecture

## 1. Architecture Overview

AI Support Copilot is a full-stack application that combines a React frontend, FastAPI backend, PostgreSQL with pgvector, and an Ollama-hosted language model.

The architecture separates user interaction, API orchestration, retrieval, language model generation, and persistence.

### High-Level Architecture

```mermaid
flowchart TB
    User([User])

    subgraph Frontend
        UI[React + TypeScript]
        APIClient[API Client]
        SSE[SSE Stream Handler]
    end

    subgraph Backend
        Routes[FastAPI Routes]
        Chat[Chat Service]
        Streaming[Streaming Chat Service]
        Retrieval[Retrieval Service]
        Conversation[Conversation Service]
        Embeddings[Embedding Service]
        Prompt[Prompt Builder]
    end

    subgraph Infrastructure
        DB[(PostgreSQL + pgvector)]
        Ollama[Ollama LLM]
    end

    User --> UI
    UI --> APIClient
    UI --> SSE

    APIClient --> Routes
    SSE --> Routes

    Routes --> Chat
    Routes --> Streaming
    Routes --> Conversation

    Chat --> Retrieval
    Streaming --> Retrieval
    Retrieval --> Embeddings
    Retrieval --> DB

    Chat --> Prompt
    Streaming --> Prompt

    Prompt --> Ollama
    Ollama --> Chat
    Ollama --> Streaming

    Conversation --> DB
```

## 2. Technology Responsibilities

| Component | Responsibility |
|---|---|
| React | User interface and conversation management |
| TypeScript | Frontend type safety |
| FastAPI | REST API and streaming endpoints |
| SQLAlchemy | Database access and ORM |
| PostgreSQL | Persistent application data |
| pgvector | Vector similarity search |
| Sentence Transformers | Text embedding generation |
| Ollama | Local LLM inference |
| Nginx | Production frontend static-file serving |
| Docker Compose | Multi-service orchestration |
| GitHub Actions | Automated testing and build validation |

## 3. RAG Pipeline

The application uses Retrieval-Augmented Generation to ground answers in support documentation.

### Processing Flow

1. Receive a customer question.
2. Generate an embedding from the question.
3. Search document chunks using vector similarity.
4. Evaluate retrieval results against the configured confidence threshold.
5. Construct a prompt using the retrieved context.
6. Generate an answer using Ollama.
7. Validate citation chunk IDs against retrieved chunks.
8. Return the answer with citations and evaluation metadata.

### RAG Sequence Diagram

```mermaid
sequenceDiagram
    actor User
    participant API as FastAPI
    participant Chat as Chat Service
    participant Retrieval as Retrieval Service
    participant Embeddings as Embedding Model
    participant DB as PostgreSQL/pgvector
    participant LLM as Ollama

    User->>API: Submit question
    API->>Chat: Process question
    Chat->>Retrieval: Search documents
    Retrieval->>Embeddings: Generate query embedding
    Embeddings-->>Retrieval: Query vector
    Retrieval->>DB: Similarity search
    DB-->>Retrieval: Relevant chunks
    Retrieval-->>Chat: Search results

    alt No relevant context or low confidence
        Chat-->>API: Fallback response
    else Relevant context found
        Chat->>LLM: Generate grounded answer
        LLM-->>Chat: Structured answer
        Chat->>Chat: Validate citations
        Chat-->>API: Answer and citations
    end

    API-->>User: Chat response
```

## 4. Streaming Architecture

The application supports progressive responses through Server-Sent Events (SSE).

Instead of waiting for the entire answer to be generated, the backend forwards answer fragments to the frontend as they become available.

### Streaming Processing Flow

1. Frontend sends a question to the streaming endpoint.
2. Backend retrieves relevant document chunks.
3. Backend constructs a streaming answer prompt.
4. Ollama generates answer fragments.
5. Backend emits each fragment as a token event.
6. Backend performs a separate citation-generation request.
7. Backend validates citation IDs.
8. Backend emits a completion event.
9. Frontend updates the assistant message and conversation state.

### Streaming Sequence Diagram

```mermaid
sequenceDiagram
    actor User
    participant UI as React Frontend
    participant API as FastAPI Streaming Route
    participant Service as Streaming Chat Service
    participant DB as PostgreSQL
    participant LLM as Ollama

    User->>UI: Submit question
    UI->>API: POST /api/v1/chat/stream
    API->>DB: Save user message
    API->>Service: Generate streaming answer

    Service->>DB: Retrieve relevant chunks
    DB-->>Service: Retrieved context

    Service->>LLM: Generate answer stream

    loop Answer fragments
        LLM-->>Service: Text fragment
        Service-->>API: Token event
        API-->>UI: SSE token event
        UI->>UI: Append fragment
    end

    Service->>LLM: Generate citation metadata
    LLM-->>Service: Citation IDs
    Service->>Service: Validate citations

    Service-->>API: Complete event
    API->>DB: Save assistant response
    API-->>UI: SSE complete event

    UI-->>User: Display completed answer
```

### Streaming Event Types

| Event | Purpose |
|---|---|
| `token` | Delivers an answer fragment |
| `complete` | Delivers the final answer and metadata |
| `fallback` | Indicates that a safe fallback response is being returned |
| `error` | Reports an unexpected streaming failure |

### Citation Generation Strategy

Answer generation and citation generation are separate operations.

This design allows the application to stream the answer immediately without waiting for structured citation metadata.

If citation generation fails after a successful answer, the application preserves the answer and returns without citations rather than discarding the response.

## 5. Reliability and Fallback Design

The application includes multiple safeguards to reduce unsupported answers.

### Retrieval Confidence

A configurable minimum similarity threshold determines whether retrieved context is sufficiently relevant to proceed.

Current configured threshold:

```text
retrieval_min_similarity = 0.50
```

### Fallback Scenarios

| Scenario | Expected behavior |
|---|---|
| No relevant documents | Return fallback response |
| Low retrieval confidence | Return fallback response |
| LLM service failure | Return fallback response |
| Citation generation failure | Preserve answer without citations |
| Invalid citation reference | Reject citation reference |

### Design Principles

- Use retrieved knowledge rather than relying on unsupported model knowledge.
- Validate generated citations against retrieved context.
- Preserve successful answer generation when optional citation generation fails.
- Track fallback reasons for evaluation and debugging.
- Include request IDs to help trace API requests.

## 6. Data Persistence

PostgreSQL stores application data, while pgvector supports semantic document retrieval.

The project includes the following data models:

- Document
- DocumentChunk
- Conversation
- Message

Conceptually, these represent two main areas:

**Knowledge base**
- Documents and their associated chunks.
- Chunk content and vector embeddings.
- Retrieval metadata.

**Conversation history**
- Conversations.
- User and assistant messages.
- Response content and associated metadata.

The database is accessed through SQLAlchemy repositories and services.

## 7. Deployment Architecture

Docker Compose orchestrates the application services.

```mermaid
flowchart TB
    Browser([User Browser])

    subgraph Docker Compose
        Nginx[Nginx Frontend]
        Backend[FastAPI Backend]
        PostgreSQL[(PostgreSQL + pgvector)]
    end

    HostOllama[Ollama on Host Machine]

    Browser -->|Port 5173| Nginx
    Browser -->|Port 8000| Backend

    Nginx --> Backend
    Backend --> PostgreSQL
    Backend -->|host.docker.internal:11434| HostOllama
```

### Service Configuration

| Service | Container Port | Host Port |
|---|---:|---:|
| Frontend / Nginx | 80 | 5173 |
| Backend / FastAPI | 8000 | 8000 |
| PostgreSQL | 5432 | 5432 |
| Ollama | 11434 | Host machine |

Ollama runs separately on the host machine in the current deployment configuration.

PostgreSQL data is persisted using a named Docker volume.

## 8. CI/CD Architecture

GitHub Actions provides automated verification.

### Backend Workflow

- Checks out the repository.
- Configures Python.
- Starts PostgreSQL with pgvector.
- Installs dependencies.
- Initializes the test database.
- Executes backend tests.

### Frontend Workflow

- Checks out the repository.
- Configures Node.js.
- Installs dependencies.
- Runs frontend tests.
- Builds the production frontend.

Both workflows have been successfully executed against the project repository.

## 9. Testing Strategy

The project uses multiple testing levels.

| Test Layer | Purpose |
|---|---|
| Unit tests | Validate individual service behavior |
| API tests | Validate HTTP endpoints and responses |
| Streaming tests | Validate progressive token delivery and completion |
| Frontend tests | Validate components and API interactions |
| RAG evaluation | Validate retrieval, answer behavior, citations, and fallback |

### Current Verified Results

- Backend regression suite: 27 tests passed.
- Frontend suite: 8 tests passed.
- RAG evaluation: 7 of 7 cases passed.
- Frontend production build: successful.
- Docker Compose: all three application containers running.
- GitHub Actions: backend and frontend workflows green.

These results reflect the current test suite and environment.

## 10. Future Architecture Improvements

Potential future improvements include:

- Retrieval reranking.
- Larger and more diverse evaluation datasets.
- Automated RAG regression thresholds.
- LLM latency and token usage monitoring.
- Authentication and authorization.
- Production secrets management.
- Container image publishing.
- Automated deployment environments.
- Distributed tracing and observability.

---

**Project:** AI Support Copilot  
**Purpose:** Full-stack AI engineering portfolio project  
**Architecture:** Retrieval-Augmented Generation with progressive LLM streaming
