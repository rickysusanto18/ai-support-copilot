import logging
from collections.abc import Iterator

from sqlalchemy.orm import Session

from app.core.config import settings
from app.llm.ollama_client import ollama_client, LLMServiceError
from app.llm.prompt_builder import build_rag_prompt
from app.schemas.llm import LLMAnswer
from app.services.retrieval_service import search_documents

logger = logging.getLogger(__name__)


def stream_rag_answer(
    db: Session,
    question: str,
    top_k: int = 5,
    min_similarity: float | None = None,
    request_id: str | None = None,
) -> Iterator[dict]:

    threshold = (
        min_similarity
        if min_similarity is not None
        else settings.retrieval_min_similarity
    )

    search_response = search_documents(
        db=db,
        query=question,
        top_k=top_k,
        min_similarity=threshold,
    )

    if not search_response.results:
        yield {
            "event": "fallback",
            "data": {
                "answer": (
                    "I don't have enough information "
                    "to answer that question."
                ),
                "reason": "no_relevant_context",
            },
        }
        return

    retrieval_confidence = max(
        result.similarity
        for result in search_response.results
    )

    retrieved_chunk_ids = [
        result.chunk_id
        for result in search_response.results
    ]

    citation_document_ids = {
        result.chunk_id: result.document_id
        for result in search_response.results
    }

    if retrieval_confidence < threshold:
        yield {
            "event": "fallback",
            "data": {
                "answer": (
                    "I don't have enough information "
                    "to answer that question."
                ),
                "reason": "low_retrieval_confidence",
            },
        }
        return

    prompt = build_rag_prompt(question=question, results=search_response.results)

    try:
        raw_fragments = ollama_client.generate_stream(prompt)
        complete_response = "".join(raw_fragments)
        parsed_response = LLMAnswer.model_validate_json(complete_response)
    except LLMServiceError:
        logger.warning("Streaming RAG fallback: request_id=%s reason=llm_failure", request_id)

        yield {
            "event": "fallback",
            "data": {
                "answer": (
                    "Unable to generate an answer now. "
                    "Please try again later."
                ),
                "reason": "llm_failure",
            },
        }
        return

    except Exception:
        logger.exception("Streaming RAG validation failed: request_id=%s", request_id)

        yield {
            "event": "fallback",
            "data": {
                "answer": (
                    "Unable to validate the generated answer. "
                    "Please try again."
                ),
                "reason": "llm_failure",
            },
        }
        return

    retrieved_chunk_id_set = set(retrieved_chunk_ids)

    validated_citation_ids = [
        chunk_id
        for chunk_id in parsed_response.citation_chunk_id
        if chunk_id in retrieved_chunk_id_set
    ]

    citations = [
        {
            "chunk_id": chunk_id,
            "document_id": citation_document_ids[chunk_id],
        }
        for chunk_id in validated_citation_ids
    ]

    yield {
        "event": "token",
        "data": {
            "text": parsed_response.answer,
        },
    }

    yield {
        "event": "complete",
        "data": {
            "answer": parsed_response.answer,
            "confidence": retrieval_confidence,
            "citations": citations,
            "tools_used": [],
            "retrieved_chunk_ids": retrieved_chunk_ids,
        },
    }
