import logging
from collections.abc import Iterator

from sqlalchemy.orm import Session

from app.core.config import settings
from app.llm.ollama_client import ollama_client, LLMServiceError
from app.llm.prompt_builder import (build_streaming_answer_prompt, build_citation_prompt)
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

    # 1: get relevant doc chunks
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
                "answer": "I don't have enough information to answer that question",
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
                "answer": "I don't have enough information to answer that question",
                "reason": "low_retrieval_confidence",
            },
        }

        return

    # 2:stream as plain text
    answer_prompt = build_streaming_answer_prompt(
        question=question,
        result=search_response.results,
    )

    answer_parts = []

    try:
        for fragment in ollama_client.generate_stream(answer_prompt):
            if not fragment:
                continue

            answer_parts.append(fragment)

            # IMPORTANT PART: Send each fragment to FE immediately
            yield {
                "event": "token",
                "data": {
                    "text": fragment,
                },
            }

    except LLMServiceError:
        logger.exception("Streaming answer generation failed: request_id=%s", request_id)

        # If no answer sent, return a fallback
        if not answer_parts:
            yield {
                "event": "fallback",
                "data": {
                    "answer": "Unable to generate an answer now, please try again later",
                    "reason": "llm_failure",
                },
            }
            return

        # If some answer fragments already sent to FE, let the route report an error rather than presenting a partial answer
        raise

    answer = "".join(answer_parts).strip()

    if not answer:
        yield {
            "event": "fallback",
            "data": {
                "answer": "Unable to generate an answer now. Please try again later",
                "reason": "empty_llm_response",
            },
        }
        return

    # 3: Ask LLM to identify supporting citation ID.
    citation_prompt = build_citation_prompt(
        question=question,
        answer=answer,
        result=search_response.results,
    )

    validated_citation_ids = []

    try:
        citation_response = ollama_client.generate(citation_prompt)

        retrieved_chunk_id_set = set(retrieved_chunk_ids)
        seen_citation_ids = set()

        for chunk_id in citation_response.citation_chunk_id:
            if (
                chunk_id in retrieved_chunk_id_set
                and chunk_id not in seen_citation_ids
            ):
                validated_citation_ids.append(chunk_id)
                seen_citation_ids.add(chunk_id)

    except Exception:
        # The answer has already been streamed. Citation failure shouldn't discard that answer
        logger.exception("Citation generation failed: request_id=%s", request_id)

    citations = [
        {
            "chunk_id": chunk_id,
            "document_id": citation_document_ids[chunk_id],
        }

        for chunk_id in validated_citation_ids
    ]

    # 4: Send final response
    yield {
        "event": "complete",
        "data": {
            "answer": answer,
            "confidence": retrieval_confidence,
            "citations": citations,
            "tools_used": [],
            "retrieved_chunk_ids": retrieved_chunk_ids,
        },
    }
