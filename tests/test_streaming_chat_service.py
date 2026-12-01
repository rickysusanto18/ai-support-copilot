import sys

from unittest.mock import MagicMock, patch
from pathlib import Path

BACKEND_DIR = Path(__file__).resolve().parents[1] / "backend"
sys.path.insert(0, str(BACKEND_DIR))

from app.services.chat_streaming_service import stream_rag_answer


def make_search_result(
    chunk_id=3,
    document_id=3,
    similarity=0.85,
    content="Click Forgot Password to reset your password.",
):
    result = MagicMock()
    result.chunk_id = chunk_id
    result.document_id = document_id
    result.similarity = similarity
    result.content = content
    return result


def make_search_response(results):
    response = MagicMock()
    response.results = results
    return response


def test_stream_rag_answer_emits_multiple_token_events():
    results = [make_search_result()]

    with (
        patch(
            "app.services.chat_streaming_service.search_documents",
            return_value=make_search_response(results),
        ),
        patch(
            "app.services.chat_streaming_service.build_streaming_answer_prompt",
            return_value="Answer prompt",
        ),
        patch(
            "app.services.chat_streaming_service.build_citation_prompt",
            return_value="Citation prompt",
        ),
        patch(
            "app.services.chat_streaming_service.ollama_client.generate_stream",
            return_value=iter(["Click ", "Forgot Password", " to reset it."]),
        ),
        patch(
            "app.services.chat_streaming_service.ollama_client.generate",
        ) as mock_generate,
    ):
        mock_generate.return_value.citation_chunk_id = [3]

        events = list(
            stream_rag_answer(
                db=MagicMock(),
                question="How do I reset my password?",
            )
        )

    assert [event["event"] for event in events] == [
        "token",
        "token",
        "token",
        "complete",
    ]

    assert [event["data"]["text"] for event in events[:3]] == [
        "Click ",
        "Forgot Password",
        " to reset it.",
    ]

    assert events[-1]["data"]["answer"] == (
        "Click Forgot Password to reset it."
    )

    assert events[-1]["data"]["citations"] == [
        {"chunk_id": 3, "document_id": 3}
    ]


def test_stream_rag_answer_keeps_answer_when_citation_generation_fails():
    results = [make_search_result()]

    with (
        patch(
            "app.services.chat_streaming_service.search_documents",
            return_value=make_search_response(results),
        ),
        patch(
            "app.services.chat_streaming_service.build_streaming_answer_prompt",
            return_value="Answer prompt",
        ),
        patch(
            "app.services.chat_streaming_service.build_citation_prompt",
            return_value="Citation prompt",
        ),
        patch(
            "app.services.chat_streaming_service.ollama_client.generate_stream",
            return_value=iter(["Your password reset link is sent by email."]),
        ),
        patch(
            "app.services.chat_streaming_service.ollama_client.generate",
            side_effect=Exception("Citation service unavailable"),
        ),
    ):
        events = list(
            stream_rag_answer(
                db=MagicMock(),
                question="How do I reset my password?",
            )
        )

    assert events[-1]["event"] == "complete"

    assert events[-1]["data"]["answer"] == (
        "Your password reset link is sent by email."
    )

    assert events[-1]["data"]["citations"] == []


def test_stream_rag_answer_returns_fallback_without_relevant_chunks():
    with patch(
        "app.services.chat_streaming_service.search_documents",
        return_value=make_search_response([]),
    ):
        events = list(
            stream_rag_answer(
                db=MagicMock(),
                question="What is the weather on Mars?",
            )
        )

    assert len(events) == 1
    assert events[0]["event"] == "fallback"
    assert events[0]["data"]["reason"] == "no_relevant_context"
