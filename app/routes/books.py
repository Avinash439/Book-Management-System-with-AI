"""
Book routes for the API
"""
from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select, func
from typing import List

from app.models.database import Book, Review
from app.models.schemas import (
    BookCreate, BookUpdate, BookResponse, BookWithReviews, BookSummary
)
from app.utils.database import get_db
from app.utils.auth import get_current_active_user
from app.models.schemas import User
from app.services import llama_service

router = APIRouter(prefix="/books", tags=["books"])


@router.post("", response_model=BookResponse, status_code=status.HTTP_201_CREATED)
async def create_book(
    book: BookCreate,
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(get_current_active_user)
):
    """
    Create a new book
    
    Args:
        book: Book data
        db: Database session
        current_user: Authenticated user
        
    Returns:
        BookResponse: Created book
    """
    # Generate summary if content is provided
    summary = book.summary
    if summary and len(summary) > 100:
        try:
            summary = await llama_service.generate_summary(summary)
        except Exception as e:
            print(f"Error generating summary: {e}")
    
    # Create book instance
    db_book = Book(
        title=book.title,
        author=book.author,
        genre=book.genre,
        year_published=book.year_published,
        summary=summary
    )
    
    db.add(db_book)
    await db.commit()
    await db.refresh(db_book)
    
    return db_book


@router.get("", response_model=List[BookResponse])
async def get_books(
    skip: int = 0,
    limit: int = 100,
    genre: str | None = None,
    db: AsyncSession = Depends(get_db)
):
    """
    Get all books with optional filtering
    
    Args:
        skip: Number of records to skip
        limit: Maximum number of records to return
        genre: Optional genre filter
        db: Database session
        
    Returns:
        List[BookResponse]: List of books
    """
    query = select(Book)
    
    if genre:
        query = query.where(Book.genre == genre)
    
    query = query.offset(skip).limit(limit)
    
    result = await db.execute(query)
    books = result.scalars().all()
    
    return books


@router.get("/{book_id}", response_model=BookWithReviews)
async def get_book(
    book_id: int,
    db: AsyncSession = Depends(get_db)
):
    """
    Get a specific book by ID with reviews
    
    Args:
        book_id: Book ID
        db: Database session
        
    Returns:
        BookWithReviews: Book with reviews
        
    Raises:
        HTTPException: If book not found
    """
    result = await db.execute(
        select(Book).where(Book.id == book_id)
    )
    book = result.scalar_one_or_none()
    
    if not book:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=f"Book with id {book_id} not found"
        )
    
    return book


@router.put("/{book_id}", response_model=BookResponse)
async def update_book(
    book_id: int,
    book_update: BookUpdate,
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(get_current_active_user)
):
    """
    Update a book's information
    
    Args:
        book_id: Book ID
        book_update: Updated book data
        db: Database session
        current_user: Authenticated user
        
    Returns:
        BookResponse: Updated book
        
    Raises:
        HTTPException: If book not found
    """
    result = await db.execute(
        select(Book).where(Book.id == book_id)
    )
    book = result.scalar_one_or_none()
    
    if not book:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=f"Book with id {book_id} not found"
        )
    
    # Update fields
    update_data = book_update.model_dump(exclude_unset=True)
    for field, value in update_data.items():
        setattr(book, field, value)
    
    await db.commit()
    await db.refresh(book)
    
    return book


@router.delete("/{book_id}", status_code=status.HTTP_204_NO_CONTENT)
async def delete_book(
    book_id: int,
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(get_current_active_user)
):
    """
    Delete a book
    
    Args:
        book_id: Book ID
        db: Database session
        current_user: Authenticated user
        
    Raises:
        HTTPException: If book not found
    """
    result = await db.execute(
        select(Book).where(Book.id == book_id)
    )
    book = result.scalar_one_or_none()
    
    if not book:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=f"Book with id {book_id} not found"
        )
    
    await db.delete(book)
    await db.commit()


@router.get("/{book_id}/summary", response_model=BookSummary)
async def get_book_summary(
    book_id: int,
    db: AsyncSession = Depends(get_db)
):
    """
    Get book summary with aggregated ratings and review summary
    
    Args:
        book_id: Book ID
        db: Database session
        
    Returns:
        BookSummary: Book summary with ratings
        
    Raises:
        HTTPException: If book not found
    """
    # Get book
    result = await db.execute(
        select(Book).where(Book.id == book_id)
    )
    book = result.scalar_one_or_none()
    
    if not book:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=f"Book with id {book_id} not found"
        )
    
    # Get review statistics
    stats_result = await db.execute(
        select(
            func.avg(Review.rating).label('avg_rating'),
            func.count(Review.id).label('total_reviews')
        ).where(Review.book_id == book_id)
    )
    stats = stats_result.one()
    
    # Get reviews for summary generation
    reviews_result = await db.execute(
        select(Review.review_text).where(Review.book_id == book_id).limit(10)
    )
    review_texts = [r[0] for r in reviews_result.all()]
    
    # Generate review summary
    review_summary = None
    if review_texts:
        try:
            review_summary = await llama_service.generate_review_summary(review_texts)
        except Exception as e:
            print(f"Error generating review summary: {e}")
    
    return BookSummary(
        book_id=int(book.id),  # type: ignore
        title=str(book.title),  # type: ignore
        author=str(book.author),  # type: ignore
        summary=str(book.summary) if book.summary else None,  # type: ignore
        average_rating=float(stats.avg_rating) if stats.avg_rating else None,
        total_reviews=stats.total_reviews,
        review_summary=review_summary
    )

