"""
Main FastAPI application
"""
from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from contextlib import asynccontextmanager
import os
from dotenv import load_dotenv

from app.utils.database import init_db, close_db
from app.routes import (
    auth_router,
    books_router,
    reviews_router,
    recommendations_router,
    ai_router
)

load_dotenv()


@asynccontextmanager
async def lifespan(app: FastAPI):
    """
    Lifespan context manager for startup and shutdown events
    """
    # Startup
    print("Starting up...")
    await init_db()
    print("Database initialized")
    
    yield
    
    # Shutdown
    print("Shutting down...")
    await close_db()
    print("Database connections closed")


# Create FastAPI app
app = FastAPI(
    title=os.getenv("APP_NAME", "Book Management System"),
    version=os.getenv("APP_VERSION", "1.0.0"),
    description="Intelligent Book Management System with AI-powered summaries and recommendations",
    lifespan=lifespan
)

# Configure CORS
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],  # In production, specify actual origins
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# Include routers
app.include_router(auth_router)
app.include_router(books_router)
app.include_router(reviews_router)
app.include_router(recommendations_router)
app.include_router(ai_router)


@app.get("/")
async def root():
    """
    Root endpoint
    
    Returns:
        dict: Welcome message
    """
    return {
        "message": "Welcome to the Book Management System API",
        "version": os.getenv("APP_VERSION", "1.0.0"),
        "docs": "/docs",
        "redoc": "/redoc"
    }


@app.get("/health")
async def health_check():
    """
    Health check endpoint
    
    Returns:
        dict: Health status
    """
    return {"status": "healthy"}


if __name__ == "__main__":
    import uvicorn
    
    host = os.getenv("HOST", "0.0.0.0")
    port = int(os.getenv("PORT", "8000"))
    debug = os.getenv("DEBUG", "False") == "True"
    
    uvicorn.run(
        "app.main:app",
        host=host,
        port=port,
        reload=debug
    )


