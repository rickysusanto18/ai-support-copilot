
from datetime import datetime, timezone

from sqlalchemy.orm import Session, joinedload

from app.models.conversation import Conversation
from app.models.message import Message

def create_conversation(db: Session, title: str) -> Conversation:
    conversation = Conversation(title=title)

    db.add(conversation)
    db.commit()
    db.refresh(conversation)

    return conversation

def get_conversation(db: Session, conversation_id: int) -> Conversation | None:
    return (
        db.query(Conversation)
        .filter(Conversation.id == conversation_id)
        .first()
    )

def get_conversation_with_messages(db: Session, conversation_id: int) -> Conversation | None:
    return (
        db.query(Conversation)
        # retrieves convo and the messages together, avoid unnecessary DB query when displaying conversation history
        .options(joinedload(Conversation.messages))
        .filter(Conversation.id == conversation_id)
        .first()
    )

def list_conversations(db: Session, limit: int = 50, offset: int = 0) -> list[Conversation]:
    return (
        db.query(Conversation)
        .order_by(Conversation.updated_at.desc())
        .offset(offset)
        .limit(limit)
        .all()
    )

def add_message(
    db: Session,
    conversation_id: int,
    role: str,
    content: str,
    citations: list | None = None,
    confidence: float | None = None,
    request_id: str | None = None,
) -> Message | None:
    conversation = get_conversation(db, conversation_id)

    if conversation is None:
        return None

    message = Message(
        conversation_id=conversation_id,
        role=role,
        content=content,
        citations=citations or [],
        confidence=confidence,
        request_id=request_id,
    )

    conversation.updated_at = datetime.now(timezone.utc)

    db.add(message)
    db.commit()
    db.refresh(message)

    return message

def delete_conversation(db: Session, conversation_id: int) -> bool:
    conversation = get_conversation(db, conversation_id)

    if conversation is None:
        return False

    db.delete(conversation)
    db.commit()

    return True