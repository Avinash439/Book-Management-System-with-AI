"""
Pydantic schemas for request/response validation
"""
from pydantic import BaseModel, Field, validator
from typing import Optional, List
from datetime import datetime


class BookBase(BaseModel):
    """Base schema for Book"""
    title: str = Field(..., min_length=1, max_length=255)
    author: str = Field(..., min_length=1, max_length=255)
    genre: str = Field(..., min_length=1, max_length=100)
    year_published: int = Field(..., ge=1000, le=9999)
    summary: Optional[str] = None


class BookCreate(BookBase):
    """Schema for creating a book"""
    pass


class BookUpdate(BaseModel):
    """Schema for updating a book"""
    title: Optional[str] = Field(None, min_length=1, max_length=255)
    author: Optional[str] = Field(None, min_length=1, max_length=255)
    genre: Optional[str] = Field(None, min_length=1, max_length=100)
    year_published: Optional[int] = Field(None, ge=1000, le=9999)
    summary: Optional[str] = None


class BookResponse(BookBase):
    """Schema for book response"""
    id: int
    created_at: datetime
    updated_at: datetime

    class Config:
        from_attributes = True


class ReviewBase(BaseModel):
    """Base schema for Review"""
    user_id: str = Field(..., min_length=1, max_length=100)
    review_text: str = Field(..., min_length=1)
    rating: float = Field(..., ge=0.0, le=5.0)

    @validator('rating')
    def validate_rating(cls, v):
        if v < 0.0 or v > 5.0:
            raise ValueError('Rating must be between 0.0 and 5.0')
        return round(v, 1)


class ReviewCreate(ReviewBase):
    """Schema for creating a review"""
    pass


class ReviewResponse(ReviewBase):
    """Schema for review response"""
    id: int
    book_id: int
    created_at: datetime
    updated_at: datetime

    class Config:
        from_attributes = True


class BookWithReviews(BookResponse):
    """Schema for book with reviews"""
    reviews: List[ReviewResponse] = []


class BookSummary(BaseModel):
    """Schema for book summary with aggregated ratings"""
    book_id: int
    title: str
    author: str
    summary: Optional[str]
    average_rating: Optional[float]
    total_reviews: int
    review_summary: Optional[str]


class GenerateSummaryRequest(BaseModel):
    """Schema for generating summary"""
    content: str = Field(..., min_length=10)
    max_tokens: Optional[int] = Field(500, ge=50, le=2000)


class GenerateSummaryResponse(BaseModel):
    """Schema for summary response"""
    summary: str


class RecommendationRequest(BaseModel):
    """Schema for book recommendation request"""
    genre: Optional[str] = None
    min_rating: Optional[float] = Field(None, ge=0.0, le=5.0)
    limit: Optional[int] = Field(5, ge=1, le=20)


class RecommendationResponse(BaseModel):
    """Schema for recommendation response"""
    books: List[BookResponse]
    recommendation_score: Optional[float] = None


class Token(BaseModel):
    """Schema for authentication token"""
    access_token: str
    token_type: str


class TokenData(BaseModel):
    """Schema for token data"""
    username: Optional[str] = None


class User(BaseModel):
    """Schema for user"""
    username: str
    email: Optional[str] = None
    full_name: Optional[str] = None
    disabled: Optional[bool] = None


class UserInDB(User):
    """Schema for user in database"""
    hashed_password: str


