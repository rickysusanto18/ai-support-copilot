from app.db.database import Base, engine
from app.models.document import Document
from app.models.document_chunk import DocumentChunk
from app.models.conversation import Conversation
from app.models.message import Message

def init_db() -> None:
    Base.metadata.create_all(bind=engine)