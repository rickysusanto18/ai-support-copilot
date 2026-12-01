import sys
from pathlib import Path

import pytest
from sqlalchemy import text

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
    """
    Enable pgvector and create all database tables
    before running the test suite.
    """

    print("\nInitializing test database...")

    print("Registered tables:", list(Base.metadata.tables.keys()))

    with engine.begin() as connection:
        # Enable PostgreSQL vector extension.
        connection.execute(
            text("CREATE EXTENSION IF NOT EXISTS vector")
        )

    # Create all registered tables.
    Base.metadata.create_all(bind=engine)

    print("Database initialization completed.")

    yield
