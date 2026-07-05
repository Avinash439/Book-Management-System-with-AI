"""
Tests for book endpoints
"""
import pytest
from httpx import AsyncClient
from app.main import app


@pytest.mark.asyncio
async def test_create_book(async_client: AsyncClient, auth_headers: dict):
    """Test creating a new book"""
    book_data = {
        "title": "Test Book",
        "author": "Test Author",
        "genre": "Fiction",
        "year_published": 2023,
        "summary": "A test book summary"
    }
    
    response = await async_client.post(
        "/books",
        json=book_data,
        headers=auth_headers
    )
    
    assert response.status_code == 201
    data = response.json()
    assert data["title"] == book_data["title"]
    assert data["author"] == book_data["author"]
    assert "id" in data


@pytest.mark.asyncio
async def test_get_books(async_client: AsyncClient):
    """Test getting all books"""
    response = await async_client.get("/books")
    
    assert response.status_code == 200
    data = response.json()
    assert isinstance(data, list)


@pytest.mark.asyncio
async def test_get_book_by_id(async_client: AsyncClient, sample_book: dict):
    """Test getting a specific book"""
    book_id = sample_book["id"]
    
    response = await async_client.get(f"/books/{book_id}")
    
    assert response.status_code == 200
    data = response.json()
    assert data["id"] == book_id
    assert data["title"] == sample_book["title"]


@pytest.mark.asyncio
async def test_get_nonexistent_book(async_client: AsyncClient):
    """Test getting a non-existent book"""
    response = await async_client.get("/books/99999")
    
    assert response.status_code == 404


@pytest.mark.asyncio
async def test_update_book(async_client: AsyncClient, sample_book: dict, auth_headers: dict):
    """Test updating a book"""
    book_id = sample_book["id"]
    update_data = {
        "title": "Updated Title"
    }
    
    response = await async_client.put(
        f"/books/{book_id}",
        json=update_data,
        headers=auth_headers
    )
    
    assert response.status_code == 200
    data = response.json()
    assert data["title"] == update_data["title"]


@pytest.mark.asyncio
async def test_delete_book(async_client: AsyncClient, sample_book: dict, auth_headers: dict):
    """Test deleting a book"""
    book_id = sample_book["id"]
    
    response = await async_client.delete(
        f"/books/{book_id}",
        headers=auth_headers
    )
    
    assert response.status_code == 204
    
    # Verify book is deleted
    get_response = await async_client.get(f"/books/{book_id}")
    assert get_response.status_code == 404


@pytest.mark.asyncio
async def test_get_book_summary(async_client: AsyncClient, sample_book_with_reviews: dict):
    """Test getting book summary with ratings"""
    book_id = sample_book_with_reviews["id"]
    
    response = await async_client.get(f"/books/{book_id}/summary")
    
    assert response.status_code == 200
    data = response.json()
    assert data["book_id"] == book_id
    assert "average_rating" in data
    assert "total_reviews" in data


