"""
Script to initialize the database
"""
import asyncio
import sys
import os

# Add parent directory to path
sys.path.append(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from app.utils.database import init_db, close_db


async def main():
    """
    Initialize database tables
    """
    print("Initializing database...")
    
    try:
        await init_db()
        print("Database initialized successfully!")
        print("Tables created: books, reviews")
    except Exception as e:
        print(f"Error initializing database: {e}")
        raise
    finally:
        await close_db()
        print("Database connections closed")


if __name__ == "__main__":
    asyncio.run(main())


