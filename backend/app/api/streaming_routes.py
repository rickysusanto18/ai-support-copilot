import json
import logging

from fastapi import APIRouter, Depends, HTTPException, Request
from fastapi.responses import StreamingResponse
from sqlalchemy.orm import Session

from app.db.database import get_db
from app.schemas.chat import ChatRequest
from app.services.chat_streaming_service import stream_rag_answer
from app.services.conversation_service import (
    create_conversation,
    get_conversation,
    save_message,
)

logger = logging.getLogger(__name__)

router = APIRouter(prefix="/chat", tags=["Streaming Chat"])


def format_sse(event: str, data: dict) -> str:
    """Format a Server-Sent Event"""
    return (
        f"event: {event}\n"
        f"data: {json.dumps(data)}\n\n"
    )


@router.post("/stream")
def stream_chat(
    chat_request: ChatRequest,
    http_request: Request,
    db: Session = Depends(get_db),
):
    request_id = http_request.state.request_id

    # Create a new conversation
    if chat_request.conversation_id is None:
        conversation = create_conversation(
            db=db,
            first_message=chat_request.message,
        )
    # Or just retrieve the existing one 
    else:
        conversation = get_conversation(
            db=db,
            conversation_id=chat_request.conversation_id,
        )

        if conversation is None:
            raise HTTPException(
                status_code=404,
                detail="Conversation not found.",
            )

    # Save the user's message before starting generation 
    save_message(
        db=db,
        conversation_id=conversation.id,
        role="user",
        content=chat_request.message,
        request_id=request_id,
    )

    def event_stream():
        try:
            for event in stream_rag_answer(
                db=db,
                question=chat_request.message,
                request_id=request_id,
            ):
                event_data = event["data"]

                if event["event"] == "complete":
                    # Save the validated assistant response
                    save_message(
                        db=db,
                        conversation_id=conversation.id,
                        role="assistant",
                        content=event_data["answer"],
                        citations=event_data["citations"],
                        confidence=event_data["confidence"],
                        request_id=request_id,
                    )

                    event_data["conversation_id"] = conversation.id
                    event_data["request_id"] = request_id

                elif event["event"] == "fallback":
                    # If got fallback, also kena save
                    save_message(
                        db=db,
                        conversation_id=conversation.id,
                        role="assistant",
                        content=event_data["answer"],
                        citations=[],
                        confidence=0.0,
                        request_id=request_id,
                    )

                    event_data["conversation_id"] = conversation.id
                    event_data["request_id"] = request_id

                yield format_sse(event["event"], event_data)

        except Exception:
            logger.exception("Streaming request failed: request_id=%s", request_id)

            yield format_sse(
                "error",
                {
                    "message": "An unexpected streaming error occurred",
                    "request_id": request_id,
                },
            )

    return StreamingResponse(
        event_stream(),
        media_type="text/event-stream",
        headers={
            "Cache-Control": "no-cache",
            "X-Accel-Buffering": "no",
            "X-Request-ID": request_id,
        },
    )
