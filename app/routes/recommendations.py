"""
Recommendation routes for the API
"""
from fastapi import APIRouter, Depends, Query
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select, func
from typing import List

from app.models.database import Book, Review
from app.models.schemas import RecommendationRequest, BookResponse
from app.utils.database import get_db
from app.services import ml_service

router = APIRouter(prefix="/recommendations", tags=["recommendations"])


@router.get("", response_model=List[BookResponse])
async def get_recommendations(
    genre: str | None = Query(None, description="Filter by genre"),
    min_rating: float | None = Query(None, ge=0.0, le=5.0, description="Minimum average rating"),
    limit: int = Query(5, ge=1, le=20, description="Number of recommendations"),
    db: AsyncSession = Depends(get_db)
):
    """
    Get book recommendations based on user preferences
    
    Args:
        genre: Optional genre filter
        min_rating: Optional minimum rating filter
        limit: Maximum number of recommendations
        db: Database session
        
    Returns:
        List[BookResponse]: List of recommended books
    """
    # Build query to get books with their average ratings
    query = select(
        Book,
        func.coalesce(func.avg(Review.rating), 0.0).label('avg_rating'),
        func.count(Review.id).label('review_count')
    ).outerjoin(Review, Book.id == Review.book_id).group_by(Book.id)
    
    # Apply genre filter if provided
    if genre:
        query = query.where(Book.genre == genre)
    
    # Execute query
    result = await db.execute(query)
    books_with_stats = result.all()
    
    # Prepare books data for ML service
    books_data = []
    for book, avg_rating, review_count in books_with_stats:
        book_dict = {
            'id': int(book.id),  # type: ignore
            'title': str(book.title),  # type: ignore
            'author': str(book.author),  # type: ignore
            'genre': str(book.genre),  # type: ignore
            'year_published': int(book.year_published),  # type: ignore
            'summary': str(book.summary) if book.summary else None,  # type: ignore
            'avg_rating': float(avg_rating),
            'review_count': int(review_count),
            'created_at': book.created_at,  # type: ignore
            'updated_at': book.updated_at  # type: ignore
        }
        books_data.append(book_dict)
    
    # Get recommendations from ML service
    recommendations = ml_service.get_recommendations(
        books=books_data,
        genre_filter=genre,
        min_rating=min_rating,
        limit=limit
    )
    
    # Extract books from recommendations
    recommended_books = []
    for book_dict, score in recommendations:
        # Convert dict back to Book model for response
        book_response = BookResponse(
            id=book_dict['id'],
            title=book_dict['title'],
            author=book_dict['author'],
            genre=book_dict['genre'],
            year_published=book_dict['year_published'],
            summary=book_dict['summary'],
            created_at=book_dict['created_at'],
            updated_at=book_dict['updated_at']
        )
        recommended_books.append(book_response)
    
    return recommended_books


