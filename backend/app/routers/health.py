"""
Health check endpoints
"""
from datetime import datetime
from fastapi import APIRouter, Depends
from sqlalchemy.orm import Session
from sqlalchemy import text
from app.database import get_db
from app.services.amo_auth_service import AmoAuthService
from app.services.amo_service import AmoService

router = APIRouter(prefix="/health", tags=["health"])


@router.get("")
async def health_check(db: Session = Depends(get_db)):
    """Basic health check"""
    try:
        # Check database
        db.execute(text("SELECT 1"))
        
        return {
            "status": "healthy",
            "database": "connected",
            "timestamp": datetime.now().isoformat()
        }
    except Exception as e:
        return {
            "status": "unhealthy",
            "error": str(e),
            "timestamp": datetime.now().isoformat()
        }


@router.get("/amocrm")
async def amocrm_health():
    """Check AmoCRM connectivity"""
    auth_service = AmoAuthService()
    amo_service = AmoService(auth_service)
    
    health = await amo_service.health_check()
    return health

