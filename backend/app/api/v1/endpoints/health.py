from fastapi import APIRouter, Depends
from sqlalchemy.orm import Session
from app.db.session import get_db

router = APIRouter()


@router.get("")
async def health_check():
    return {"status": "healthy"}


@router.get("/db")
async def db_health_check(db: Session = Depends(get_db)):
    try:
        # Simple query to check database connection
        db.execute("SELECT 1")
        return {"status": "healthy", "database": "connected"}
    except Exception as e:
        return {"status": "unhealthy", "database": "disconnected", "error": str(e)}