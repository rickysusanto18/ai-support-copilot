from sqlalchemy.orm import Session

from app.models.conversation import Conversation
from app.models.message import Message
from app.repositories import conversation_repository

def create_conversation(db: Session, first_message: str) -> Conversation:
    title = first_message.strip().replace("\n", " ")

    if len(title) > 60:
        title = title[:57] + "..." #biar jgn kepanjangan

    if not title:
        title = "New conversation"

    return conversation_repository.create_conversation(
        db=db,
        title=title,
    )

def get_conversation(db: Session, conversation_id: int) -> Conversation | None:
    return conversation_repository.get_conversation_with_messages(
        db=db,
        conversation_id=conversation_id,
    )

def list_conversations(db: Session, limit: int = 50, offset: int = 0) -> list[Conversation]:
    return conversation_repository.list_conversations(
        db=db,
        limit=limit,
        offset=offset,
    )

def save_message(
    db: Session,
    conversation_id: int,
    role: str,
    content: str,
    citations: list | None = None,
    confidence: float | None = None,
    request_id: str | None = None,
) -> Message | None:
    if role not in {"user", "assistant"}:
        raise ValueError("Message role must be 'user' or 'assistant'.")

    return conversation_repository.add_message(
        db=db,
        conversation_id=conversation_id,
        role=role,
        content=content,
        citations=citations,
        confidence=confidence,
        request_id=request_id,
    )


def delete_conversation(db: Session, conversation_id: int) -> bool:
    return conversation_repository.delete_conversation(
        db=db,
        conversation_id=conversation_id,
    )
