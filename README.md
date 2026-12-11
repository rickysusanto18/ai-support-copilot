# AI Support Copilot

Hi Everyone,
This is my personal project for AI Support Copilot. this project is focusing on text-to-text RAG System that is ready for production deployment. 


# AI Support Copilot

An AI-powered customer support assistant built with **FastAPI, React, PostgreSQL, pgvector, and Ollama**. The application uses Retrieval-Augmented Generation (RAG) to answer customer questions using a knowledge base, provide citations, and safely fall back when relevant information is unavailable.

![Python](https://img.shields.io/badge/Python-3.12-blue)
![FastAPI](https://img.shields.io/badge/FastAPI-Backend-009688)
![React](https://img.shields.io/badge/React-19-61DAFB)
![TypeScript](https://img.shields.io/badge/TypeScript-Frontend-3178C6)
![PostgreSQL](https://img.shields.io/badge/PostgreSQL-pgvector-4169E1)
![Docker](https://img.shields.io/badge/Docker-Compose-2496ED)

## Overview

AI Support Copilot demonstrates how to build a full-stack AI application that combines semantic document retrieval with large language models.

Instead of relying exclusively on an LLM's pretrained knowledge, the application retrieves relevant knowledge-base content and uses that context to generate grounded responses.

The project focuses on:

- Full-stack application development.
- Retrieval-Augmented Generation (RAG).
- Semantic search and vector embeddings.
- Structured LLM responses and citation validation.
- Progressive AI response streaming using Server-Sent Events (SSE).
- Conversation persistence.
- Confidence-based fallback behavior.
- Automated testing and RAG evaluation.
- Docker-based deployment and GitHub Actions CI.

## Key Features

### 1. Retrieval-Augmented Generation

- Converts document content into vector embeddings.
- Stores and searches embeddings using PostgreSQL and pgvector.
- Retrieves relevant document chunks using semantic similarity.
- Uses retrieved content as context for LLM responses.

### 2. Grounded AI Responses

- Generates answers using retrieved knowledge-base content.
- Provides citations linked to retrieved document chunks.
- Validates citations against the retrieved results.
- Avoids presenting unsupported information as established knowledge.

### 3. Streaming Responses

- Streams generated answer fragments progressively using Server-Sent Events.
- Separates answer generation from citation generation.
- Preserves the generated answer if citation generation fails.
- Handles streaming failures and fallback responses.

### 4. Reliability and Fallback Handling

- Configurable retrieval confidence threshold.
- Fallback when no relevant context is found.
- Fallback when retrieval confidence is insufficient.
- Handles LLM service failures.
- Tracks fallback reasons and RAG evaluation metrics.

### 5. Conversation Management

- Creates and manages conversations.
- Persists user and assistant messages.
- Retrieves previous conversations.
- Supports conversation history and citations.

### 6. Testing and Evaluation

- Backend unit and API tests.
- Streaming service tests.
- Frontend component and API tests.
- RAG evaluation dataset with supported and unsupported questions.
- Citation validation and fallback behavior evaluation.

## Technology Stack

| Layer | Technologies |
|---|---|
| Frontend | React 19, TypeScript, Vite |
| Backend | Python, FastAPI |
| Database | PostgreSQL 16, pgvector |
| ORM | SQLAlchemy |
| Embeddings | Sentence Transformers |
| Embedding model | all-MiniLM-L6-v2 |
| LLM runtime | Ollama |
| LLM model | llama3.2 |
| Communication | REST API, Server-Sent Events |
| Testing | pytest, Vitest, React Testing Library |
| Containerization | Docker, Docker Compose |
| CI/CD | GitHub Actions |

## Architecture

```mermaid
flowchart TB
    U[User] --> FE[React + TypeScript]
    FE --> API[FastAPI Backend]

    API --> CS[Chat Service]
    CS --> RET[Retrieval Service]

    RET --> EMB[Sentence Transformers]
    RET --> DB[(PostgreSQL + pgvector)]

    CS --> LLM[Ollama LLM]
    LLM --> CS

    CS --> API
    API --> FE

    API --> CONV[Conversation Service]
    CONV --> DB
```

### RAG Pipeline

1. Receive a customer question.
2. Generate an embedding for the question.
3. Search the vector database for relevant document chunks.
4. Evaluate retrieval relevance and confidence.
5. Generate an answer using retrieved context.
6. Validate citation references.
7. Return the answer, citations, and evaluation metadata.
8. Use a fallback response when the question cannot be answered reliably.

## Project Structure

```text
ai-support-copilot/
├── .github/
│   └── workflows/
│       ├── tests.yml
│       └── frontend.yml
├── backend/
│   ├── app/
│   │   ├── api/
│   │   ├── core/
│   │   ├── db/
│   │   ├── llm/
│   │   ├── models/
│   │   ├── rag/
│   │   ├── repositories/
│   │   ├── schemas/
│   │   └── services/
│   ├── Dockerfile
│   ├── .dockerignore
│   └── requirements.txt
├── frontend/
│   ├── src/
│   │   ├── api/
│   │   ├── components/
│   │   ├── App.tsx
│   │   └── App.css
│   ├── Dockerfile
│   ├── nginx.conf
│   └── package.json
├── tests/
│   └── evaluation/
│       ├── test_cases.json
│       ├── test_evaluation.py
│       └── run_evaluation.py
└── docker-compose.yml
```

## Prerequisites

For Docker-based execution:

- Docker Desktop with Docker Compose.
- Ollama installed on the host machine.
- The `llama3.2` model available in Ollama.

For local development:

- Python 3.12 recommended.
- Node.js 22.
- PostgreSQL 16 with pgvector.
- Ollama.

## Getting Started with Docker

### 1. Clone the repository

```bash
git clone https://github.com/YOUR_USERNAME/ai-support-copilot.git
cd ai-support-copilot
```

Replace `YOUR_USERNAME` with your GitHub username.

### 2. Download the LLM model

```bash
ollama pull llama3.2
```

Make sure Ollama is running on your host machine.

### 3. Start the application

```bash
docker compose up -d --build
```

### 4. Access the application

| Service | URL |
|---|---|
| Frontend | http://localhost:5173 |
| Backend API | http://localhost:8000 |
| API documentation | http://localhost:8000/docs |
| PostgreSQL | localhost:5432 |

The Docker Compose configuration connects the backend to PostgreSQL and to Ollama running on the host.

### 5. Stop the application

```bash
docker compose down
```

The PostgreSQL data volume is preserved when containers are stopped and removed.

## Local Development

### Backend

Create and activate a virtual environment:

```bash
cd backend
python -m venv .venv
```

Windows PowerShell:

```powershell
.\.venv\Scripts\Activate.ps1
```

Install dependencies:

```bash
pip install -r requirements.txt
```

Configure the database connection and Ollama settings using environment variables or your local `.env` file.

Initialize the database:

```bash
python -m app.db.init_db
```

Start FastAPI:

```bash
uvicorn app.main:app --reload
```

### Frontend

Open another terminal:

```bash
cd frontend
npm ci
npm run dev
```

Configure `VITE_API_BASE_URL` if your backend is running at a different address.

## Running Tests

### Backend tests

From the project root:

```bash
pytest -vv
```

### RAG evaluation

```bash
python tests/evaluation/run_evaluation.py
```

### Frontend tests

```bash
cd frontend
npm test -- --run
```

### Frontend production build

```bash
npm run build
```

## RAG Evaluation

The evaluation dataset contains seven test cases covering:

- Password reset.
- Forgotten password.
- Refund policy.
- Money-back requests.
- Unsupported cancellation requests.
- Unrelated sushi questions.
- Unrelated Kubernetes questions.

The evaluation validates:

- Expected answer behavior.
- Retrieval relevance.
- Citation validity.
- Fallback behavior.
- Fallback reason tracking.

The initial evaluation suite achieved a **100% pass rate across seven test cases**.

The automated evaluation tests also validate invalid citation references, weak retrieval, and LLM failure scenarios.

*Evaluation results represent the current test dataset and are not a guarantee of accuracy for all possible questions.*

## Continuous Integration

GitHub Actions automatically validates the application.

### Backend workflow

- Sets up Python.
- Starts a PostgreSQL + pgvector service.
- Installs backend dependencies.
- Initializes the test database.
- Runs backend tests.

### Frontend workflow

- Sets up Node.js.
- Installs dependencies using `npm ci`.
- Runs frontend tests.
- Builds the production frontend.

Both workflows have passed during project verification.

## Future Improvements

Potential next improvements include:

- Expand the RAG evaluation dataset and introduce regression thresholds.
- Add retrieval and generation quality metrics.
- Implement LLM observability and latency monitoring.
- Add authentication and role-based access control.
- Introduce document ingestion and management interfaces.
- Add automated container publishing and deployment.
- Evaluate retrieval and reranking strategies.

## Engineering Focus

This project demonstrates practical engineering across several areas:

- Full-stack development.
- Backend API design.
- Database modeling and vector search.
- Applied AI and RAG architecture.
- LLM integration and structured outputs.
- Streaming communication.
- Error handling and reliability.
- Automated testing and evaluation.
- Containerization and CI/CD.

---

**Built as a hands-on AI engineering and full-stack software development portfolio project.**

## Application Screenshots

### Main Interface
![Main Interface](docs/screenshots/main-interface.png)

### RAG Answer
![RAG Answer](docs/screenshots/rag-answer.png)

### Streaming Response
![Streaming Response](docs/screenshots/streaming-response.png)

### Fallback Handling
![Fallback Response](docs/screenshots/fallback-mechanism.png)