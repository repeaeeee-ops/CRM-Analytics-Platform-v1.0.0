"""
Zoom Meetings API endpoints
Report for Zoom meetings with confirmed_zoom_by_cc
"""
from typing import Optional
from fastapi import APIRouter, Depends, Query
from sqlalchemy.orm import Session

from app.database import get_db
from app.services.zoom_meetings_service import ZoomMeetingsService

router = APIRouter(prefix="/zoom-meetings", tags=["zoom-meetings"])


def get_zoom_meetings_service(db: Session = Depends(get_db)) -> ZoomMeetingsService:
    """Dependency to get ZoomMeetingsService instance"""
    return ZoomMeetingsService(db)


@router.get("")
async def get_zoom_meetings(
    limit: int = Query(default=200, ge=1, le=1000),
    offset: int = Query(default=0, ge=0),
    month: Optional[int] = Query(default=None, ge=1, le=12),
    service: ZoomMeetingsService = Depends(get_zoom_meetings_service)
):
    """
    Get Zoom meetings report
    
    ⚠️ DEPRECATED: This endpoint is deprecated. Use /zoom-by-cc instead.
    
    Returns deals with confirmed_zoom_by_cc = 'true' that have meeting_is_scheduled = 1
    with agents from specified groups.
    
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
    from loguru import logger
    logger.warning("⚠️ Deprecated endpoint /zoom-meetings called; use /zoom-by-cc instead")
    return service.get_zoom_meetings(limit=limit, offset=offset, month=month)


@router.get("/stats")
async def get_zoom_meetings_stats(
    service: ZoomMeetingsService = Depends(get_zoom_meetings_service)
):
    """
    Get statistics for Zoom meetings
    
    ⚠️ DEPRECATED: This endpoint is deprecated. Use /zoom-by-cc/stats instead.
    
    Returns aggregated statistics about Zoom meetings
    """
    from loguru import logger
    logger.warning("⚠️ Deprecated endpoint /zoom-meetings/stats called; use /zoom-by-cc/stats instead")
    # Get all meetings for stats
    all_meetings = service.get_zoom_meetings(limit=10000, offset=0)
    
    meetings = all_meetings["meetings"]
    
    # Calculate stats
    total_meetings = len(meetings)
    meetings_took_place = sum(1 for m in meetings if m["meeting_took_place"])
    
    # Group by agent group
    by_group = {}
    for meeting in meetings:
        group = meeting["agent_group"] or "Unknown"
        if group not in by_group:
            by_group[group] = 0
        by_group[group] += 1
    
    # Group by month
    by_month = {}
    for meeting in meetings:
        month = meeting["month"]
        if month not in by_month:
            by_month[month] = 0
        by_month[month] += 1
    
    return {
        "total_meetings": total_meetings,
        "meetings_took_place": meetings_took_place,
        "meetings_took_place_percent": round((meetings_took_place / total_meetings * 100) if total_meetings > 0 else 0, 2),
        "by_agent_group": by_group,
        "by_month": by_month
    }

