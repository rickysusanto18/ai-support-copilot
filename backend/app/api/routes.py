from fastapi import APIRouter, Depends, Request, HTTPException, status
from sqlalchemy.orm import Session

from app.db.database import get_db
from app.schemas.chat import ChatRequest, ChatResponse
from app.schemas.document import DocumentCreate, DocumentResponse
from app.schemas.search import SearchRequest, SearchResponse
from app.services import conversation_service
from app.services.document_service import create_document
from app.services.retrieval_service import search_documents
from app.services.chat_service import generate_answer

router = APIRouter()

@router.post("/chat", response_model = ChatResponse)
def chat(
    request: ChatRequest,
    http_request: Request,
    db: Session = Depends(get_db),
    ):
    if request.conversation_id is None:
        conversation = conversation_service.create_conversation(
            db=db,
            first_message=request.message,
        )
    else: 
        conversation = conversation_service.get_conversation(
            db=db,
            conversation_id=request.conversation_id,
        )

        if conversation is None:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail="Couldn't find previous conversation",
            )

    conversation_service.save_message(
        db=db,
        conversation_id=conversation.id,
        role="user",
        content=request.message,
        request_id=http_request.state.request_id,
    )

    response = generate_answer(
        db=db,
        question=request.message,
        request_id=http_request.state.request_id,
    )

    citations = [
        citation.model_dump(mode="json")
        for citation in response.citations
    ]

    conversation_service.save_message(
        db=db,
        conversation_id=conversation.id,
        role="assistant",
        content=response.answer,
        citations=citations,
        confidence=response.confidence,
        request_id=http_request.state.request_id,
    )

    
    return response.model_copy(
        update={"conversation_id": conversation.id}
    )

@router.post("/documents", response_model=DocumentResponse)
def create_document_endpoint(
    request: DocumentCreate,
    db: Session = Depends(get_db),
):
    doc = create_document(
        db=db,
        title=request.title,
        content=request.content,
        source=request.source,
    )

    return DocumentResponse(
        id=doc.id,
        title=doc.title,
        source=doc.source
    )

@router.post("/search", response_model=SearchResponse)
def search(
    request: SearchRequest,
    db: Session = Depends(get_db),
):
    return search_documents(
        db=db,
        query=request.query,
        top_k=request.top_k,
        min_similarity=request.min_similarity,
    )