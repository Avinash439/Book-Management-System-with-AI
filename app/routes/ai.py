"""
AI-related routes for the API
"""
from fastapi import APIRouter, Depends, HTTPException, status

from app.models.schemas import (
    GenerateSummaryRequest, GenerateSummaryResponse, User
)
from app.utils.auth import get_current_active_user
from app.services import llama_service

router = APIRouter(prefix="/generate-summary", tags=["ai"])


@router.post("", response_model=GenerateSummaryResponse)
async def generate_summary(
    request: GenerateSummaryRequest,
    current_user: User = Depends(get_current_active_user)
):
    """
    Generate a summary for given book content using Llama3
    
    Args:
        request: Summary generation request
        current_user: Authenticated user
        
    Returns:
        GenerateSummaryResponse: Generated summary
        
    Raises:
        HTTPException: If summary generation fails
    """
    try:
        summary = await llama_service.generate_summary(
            content=request.content,
            max_tokens=request.max_tokens
        )
        
        return GenerateSummaryResponse(summary=summary)
    
    except Exception as e:
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"Error generating summary: {str(e)}"
        )

