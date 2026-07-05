"""
Review routes for the API
"""
from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select
from typing import List

from app.models.database import Book, Review
from app.models.schemas import ReviewCreate, ReviewResponse, User
from app.utils.database import get_db
from app.utils.auth import get_current_active_user

router = APIRouter(prefix="/books", tags=["reviews"])


@router.post("/{book_id}/reviews", response_model=ReviewResponse, status_code=status.HTTP_201_CREATED)
async def create_review(
    book_id: int,
    review: ReviewCreate,
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(get_current_active_user)
):
    """
    Add a review for a book
    
    Args:
        book_id: Book ID
        review: Review data
        db: Database session
        current_user: Authenticated user
        
    Returns:
        ReviewResponse: Created review
        
    Raises:
        HTTPException: If book not found
    """
    # Check if book exists
    result = await db.execute(
        select(Book).where(Book.id == book_id)
    )
    book = result.scalar_one_or_none()
    
    if not book:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=f"Book with id {book_id} not found"
        )
    
    # Create review
    db_review = Review(
        book_id=book_id,
        user_id=review.user_id,
        review_text=review.review_text,
        rating=review.rating
    )
    
    db.add(db_review)
    await db.commit()
    await db.refresh(db_review)
    
    return db_review


@router.get("/{book_id}/reviews", response_model=List[ReviewResponse])
async def get_reviews(
    book_id: int,
    skip: int = 0,
    limit: int = 100,
    db: AsyncSession = Depends(get_db)
):
    """
    Get all reviews for a book
    
    Args:
        book_id: Book ID
        skip: Number of records to skip
        limit: Maximum number of records to return
        db: Database session
        
    Returns:
        List[ReviewResponse]: List of reviews
        
    Raises:
        HTTPException: If book not found
    """
    # Check if book exists
    result = await db.execute(
        select(Book).where(Book.id == book_id)
    )
    book = result.scalar_one_or_none()
    
    if not book:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=f"Book with id {book_id} not found"
        )
    
    # Get reviews
    reviews_result = await db.execute(
        select(Review)
        .where(Review.book_id == book_id)
        .offset(skip)
        .limit(limit)
    )
    reviews = reviews_result.scalars().all()
    
    return reviews


