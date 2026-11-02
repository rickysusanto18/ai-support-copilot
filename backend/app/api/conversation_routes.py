from fastapi import APIRouter, Depends, HTTPException, Query, Request, status
from sqlalchemy.orm import Session

from app.db.database import get_db
from app.schemas.conversation import (
    CreateConversationRequest,
    ConversationDetail,
    ConversationListResponse,
    ConversationSummary,
    MessageResponse,
)
from app.services import conversation_service


router = APIRouter(prefix="/conversations",tags=["Conversations"])


@router.post("", response_model=ConversationDetail, status_code=status.HTTP_201_CREATED)
def create_conversation(request: CreateConversationRequest, db: Session = Depends(get_db)):
    conversation = conversation_service.create_conversation(
        db=db,
        first_message=request.first_message,
    )

    conversation_service.save_message(
        db=db,
        conversation_id=conversation.id,
        role="user",
        content=request.first_message,
    )

    return conversation_service.get_conversation(
        db=db,
        conversation_id=conversation.id,
    )


@router.get("", response_model=ConversationListResponse)
def list_conversations(
    limit: int = Query(default=50, ge=1, le=100),
    offset: int = Query(default=0, ge=0),
    db: Session = Depends(get_db),
):
    conversations = conversation_service.list_conversations(
        db=db,
        limit=limit,
        offset=offset,
    )

    return {"conversations": conversations}


@router.get("/{conversation_id}", response_model=ConversationDetail)
def get_conversation(conversation_id: int, db: Session = Depends(get_db)):
    conversation = conversation_service.get_conversation(
        db=db,
        conversation_id=conversation_id,
    )

    if conversation is None:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Conversation not found")

    return conversation


@router.delete("/{conversation_id}", status_code=status.HTTP_204_NO_CONTENT)
def delete_conversation(conversation_id: int, db: Session = Depends(get_db)):
    deleted = conversation_service.delete_conversation(
        db=db,
        conversation_id=conversation_id,
    )

    if not deleted:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Conversation not found",
        )

    return None
