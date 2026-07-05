"""
Pytest configuration and fixtures
"""
import pytest
import asyncio
from typing import AsyncGenerator, Generator
from httpx import AsyncClient
from sqlalchemy.ext.asyncio import AsyncSession, create_async_engine, async_sessionmaker

from app.main import app
from app.models.database import Base, Book, Review
from app.utils.database import get_db
from app.utils.auth import create_access_token

# Test database URL
TEST_DATABASE_URL = "postgresql+asyncpg://postgres:postgres@localhost:5432/testdb"

# Create test engine
test_engine = create_async_engine(TEST_DATABASE_URL, echo=False)
TestSessionLocal = async_sessionmaker(
    test_engine,
    class_=AsyncSession,
    expire_on_commit=False
)


@pytest.fixture(scope="session")
def event_loop() -> Generator:
    """Create event loop for async tests"""
    loop = asyncio.get_event_loop_policy().new_event_loop()
    yield loop
    loop.close()


@pytest.fixture(scope="function")
async def db_session() -> AsyncGenerator[AsyncSession, None]:
    """Create test database session"""
    async with test_engine.begin() as conn:
        await conn.run_sync(Base.metadata.drop_all)
        await conn.run_sync(Base.metadata.create_all)
    
    async with TestSessionLocal() as session:
        yield session
        await session.rollback()


@pytest.fixture(scope="function")
async def async_client(db_session: AsyncSession) -> AsyncGenerator[AsyncClient, None]:
    """Create async HTTP client for testing"""
    async def override_get_db():
        yield db_session
    
    app.dependency_overrides[get_db] = override_get_db
    
    async with AsyncClient(app=app, base_url="http://test") as client:
        yield client
    
    app.dependency_overrides.clear()


@pytest.fixture
def auth_headers() -> dict:
    """Create authentication headers"""
    access_token = create_access_token(data={"sub": "testuser"})
    return {"Authorization": f"Bearer {access_token}"}


@pytest.fixture
async def sample_book(db_session: AsyncSession) -> dict:
    """Create a sample book for testing"""
    book = Book(
        title="Sample Book",
        author="Sample Author",
        genre="Fiction",
        year_published=2023,
        summary="A sample book for testing"
    )
    db_session.add(book)
    await db_session.commit()
    await db_session.refresh(book)
    
    return {
        "id": int(book.id),  # type: ignore
        "title": str(book.title),  # type: ignore
        "author": str(book.author),  # type: ignore
        "genre": str(book.genre),  # type: ignore
        "year_published": int(book.year_published),  # type: ignore
        "summary": str(book.summary) if book.summary else None  # type: ignore
    }


@pytest.fixture
async def sample_book_with_reviews(db_session: AsyncSession, sample_book: dict) -> dict:
    """Create a sample book with reviews"""
    book_id = sample_book["id"]
    
    # Add reviews
    reviews = [
        Review(book_id=book_id, user_id="user1", review_text="Great book!", rating=5.0),
        Review(book_id=book_id, user_id="user2", review_text="Good read", rating=4.0),
        Review(book_id=book_id, user_id="user3", review_text="Interesting", rating=4.5),
    ]
    
    for review in reviews:
        db_session.add(review)
    
    await db_session.commit()
    
    return sample_book

