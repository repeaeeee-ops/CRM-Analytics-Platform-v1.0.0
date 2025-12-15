"""
IBG Agents API endpoints
Agent ranking and metrics based on existing data
"""
from typing import Optional
from fastapi import APIRouter, Depends, Query
from sqlalchemy.orm import Session
from loguru import logger

from app.database import get_db
from app.services.agents_service import AgentsService
from app.schemas.agents import AgentsResponse, AgentDetailResponse

router = APIRouter(prefix="/agents", tags=["agents"])


def get_agents_service(db: Session = Depends(get_db)) -> AgentsService:
    """Dependency to get AgentsService instance"""
    return AgentsService(db)


@router.get("", response_model=AgentsResponse)
async def get_agents_ranking(
    period_type: str = Query(default="all", description="Period type: all (default for main page - shows all agents from all data)"),
    start_date: Optional[str] = Query(default=None, description="Start date (ISO format, for custom period)"),
    end_date: Optional[str] = Query(default=None, description="End date (ISO format, for custom period)"),
    group: Optional[str] = Query(default=None, description="Filter by agent group"),
    service: AgentsService = Depends(get_agents_service)
):
    """
    Get agents ranking with metrics
    
    Metrics:
    - Zoom metrics (from Zoom by CC logic): zoom_scheduled, zoom_done, zoom_no_show, zoom_conversion
    - Deal metrics (from amo_events): total_leads, closed_leads, in_work
    
    Ranking: sorted by zoom_done (descending)
    """
    logger.info(f"📥 GET /agents request: period={period_type}, group={group}")
    result = service.get_agents_ranking(
        period_type=period_type,
        start_date=start_date,
        end_date=end_date,
        group_filter=group
    )
    logger.info(f"📤 GET /agents response: {result.get('total_agents', 0)} agents, list length: {len(result.get('agents', []))}")
    return result


@router.get("/{agent_name}", response_model=AgentDetailResponse)
async def get_agent_detail(
    agent_name: str,
    period_type: str = Query(default="all", description="Period type: all (default - shows all agents from all data), this_month, last_month, last_3_months, last_6_months, last_year, this_week, custom"),
    start_date: Optional[str] = Query(default=None, description="Start date (ISO format)"),
    end_date: Optional[str] = Query(default=None, description="End date (ISO format)"),
    service: AgentsService = Depends(get_agents_service)
):
    """
    Get detailed agent profile with deals and zoom meetings
    """
    logger.info(f"📥 GET /agents/{agent_name} request")
    result = service.get_agent_detail(
        agent_name=agent_name,
        period_type=period_type,
        start_date=start_date,
        end_date=end_date
    )
    return result
