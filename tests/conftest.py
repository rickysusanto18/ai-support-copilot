import pytest
import sys

from pathlib import Path

BACKEND_DIR = Path(__file__).resolve().parents[1] / "backend"
sys.path.insert(0, str(BACKEND_DIR))

from app.db.database import Base, engine

# Import all models so SQLAlchemy registers their tables.
from app.models.document import Document
from app.models.document_chunk import DocumentChunk
from app.models.conversation import Conversation
from app.models.message import Message


@pytest.fixture(scope="session", autouse=True)
def initialize_test_database():
    print("\nInitializing test database...")

    print("Registered tables:", list(Base.metadata.tables.keys()))

    print("Database:", engine.url.database)
    print("Host:", engine.url.host)

    Base.metadata.create_all(bind=engine)

    print("Database initialization completed.")

    yield