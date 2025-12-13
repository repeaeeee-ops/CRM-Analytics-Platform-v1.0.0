"""
Analytics API endpoints
Converted from TypeScript NestJS controller
"""
from datetime import datetime, timedelta
from typing import Optional
from fastapi import APIRouter, Depends, Query
from sqlalchemy.orm import Session

from app.database import get_db
from app.services.analytics_service import AnalyticsService

router = APIRouter(prefix="/analytics", tags=["analytics"])


def get_analytics_service(db: Session = Depends(get_db)) -> AnalyticsService:
    """Dependency to get AnalyticsService instance"""
    return AnalyticsService(db)


@router.get("/summary")
async def get_summary(
    start_date: Optional[str] = Query(default=None),
    end_date: Optional[str] = Query(default=None),
    service: AnalyticsService = Depends(get_analytics_service)
):
    """Get analytics summary"""
    # Default to last 30 days
    if not end_date:
        end = datetime.now()
    else:
        end = datetime.fromisoformat(end_date)
    
    if not start_date:
        start = end - timedelta(days=30)
    else:
        start = datetime.fromisoformat(start_date)
    
    summary = service.get_analytics_summary(start, end)
    return summary


@router.get("/funnel")
async def get_funnel(
    start_date: Optional[str] = Query(default=None),
    end_date: Optional[str] = Query(default=None),
    service: AnalyticsService = Depends(get_analytics_service)
):
    """Get conversion funnel"""
    # Default to last 30 days
    if not end_date:
        end = datetime.now()
    else:
        end = datetime.fromisoformat(end_date)
    
    if not start_date:
        start = end - timedelta(days=30)
    else:
        start = datetime.fromisoformat(start_date)
    
    funnel = service.calculate_funnel(start, end)
    return funnel


@router.get("/managers")
async def get_managers_performance(
    start_date: Optional[str] = Query(default=None),
    end_date: Optional[str] = Query(default=None),
    service: AnalyticsService = Depends(get_analytics_service)
):
    """Get manager performance metrics"""
    # Default to last 30 days
    if not end_date:
        end = datetime.now()
    else:
        end = datetime.fromisoformat(end_date)
    
    if not start_date:
        start = end - timedelta(days=30)
    else:
        start = datetime.fromisoformat(start_date)
    
    managers = service.get_manager_performance(start, end)
    return {
        "period": {
            "start": start.isoformat(),
            "end": end.isoformat()
        },
        "managers": managers
    }

