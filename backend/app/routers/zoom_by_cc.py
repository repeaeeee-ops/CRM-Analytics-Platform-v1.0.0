"""
Zoom by CC API endpoints
Report for Zoom meetings by Call Center with specific filtering logic
"""
from typing import Optional
from fastapi import APIRouter, Depends, Query
from sqlalchemy.orm import Session
from loguru import logger

from app.database import get_db
from app.services.zoom_by_cc_service import ZoomByCCService

router = APIRouter(prefix="/zoom-by-cc", tags=["zoom-by-cc"])


def get_zoom_by_cc_service(db: Session = Depends(get_db)) -> ZoomByCCService:
    """Dependency to get ZoomByCCService instance"""
    return ZoomByCCService(db)


@router.get("")
async def get_zoom_by_cc(
    limit: int = Query(default=200, ge=1, le=1000),
    offset: int = Query(default=0, ge=0),
    month: Optional[int] = Query(default=None, ge=1, le=12),
    service: ZoomByCCService = Depends(get_zoom_by_cc_service)
):
    """
    Get Zoom by CC report
    
    Returns deals with:
    - lead_confirmed_zoom_by_cc == true
    - lead_status_name == 'meeting is scheduled'
    
    Parameters:
    - limit: Maximum number of records (default: 200, max: 1000)
    - offset: Number of records to skip (default: 0)
    - month: Optional filter by month (1-12)
    
    Returns:
    - meetings: List of meeting records
    - total: Total number of meetings
    - limit: Applied limit
    - offset: Applied offset
    - has_more: Whether there are more records
    """
    logger.info(f"📥 GET /zoom-by-cc request: limit={limit}, offset={offset}, month={month}")
    return service.get_zoom_by_cc(limit=limit, offset=offset, month=month)


@router.get("/stats")
async def get_zoom_by_cc_stats(
    service: ZoomByCCService = Depends(get_zoom_by_cc_service)
):
    """
    Get statistics for Zoom by CC meetings
    
    Returns aggregated statistics about Zoom by CC meetings
    """
    logger.info("📊 GET /zoom-by-cc/stats request")
    
    # Get all meetings for stats
    all_meetings = service.get_zoom_by_cc(limit=10000, offset=0)
    
    meetings = all_meetings["meetings"]
    
    # Calculate stats
    total_meetings = len(meetings)
    meetings_took_place = sum(1 for m in meetings if m.get("meeting", False))
    
    # Group by department
    by_department = {}
    for meeting in meetings:
        dept = meeting.get("department") or "Unknown"
        if dept not in by_department:
            by_department[dept] = 0
        by_department[dept] += 1
    
    # Group by month
    by_month = {}
    for meeting in meetings:
        month = meeting.get("month")
        if month:
            if month not in by_month:
                by_month[month] = 0
            by_month[month] += 1
    
    return {
        "total_meetings": total_meetings,
        "meetings_took_place": meetings_took_place,
        "meetings_took_place_percent": round((meetings_took_place / total_meetings * 100) if total_meetings > 0 else 0, 2),
        "by_department": by_department,
        "by_month": by_month
    }
