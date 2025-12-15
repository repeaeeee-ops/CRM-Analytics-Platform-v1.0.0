"""
Schema for IBG Agents API response
"""
from typing import Optional, List
from pydantic import BaseModel


class AgentMetrics(BaseModel):
    """Metrics for a single agent"""
    
    # Agent info
    agent_name: str
    agent_id: Optional[int] = None
    agent_group: Optional[str] = None
    
    # Zoom metrics (from Zoom by CC logic)
    zoom_scheduled: int = 0  # Count of Zoom by CC records where agent is Agent primary
    zoom_done: int = 0  # Count where Meeting == true
    zoom_no_show: int = 0  # zoom_scheduled - zoom_done
    zoom_conversion: float = 0.0  # zoom_done / zoom_scheduled * 100 if zoom_scheduled > 0
    
    # Deal metrics (from amo_events)
    total_leads: int = 0  # Unique lead_id count where agent is responsible
    closed_leads: int = 0  # Leads with final status (won/lost) where agent is responsible in last event
    in_work: int = 0  # Leads with non-final status where agent is responsible in last event
    
    # Ranking score
    zoom_score: int = 0  # Primary ranking metric = zoom_done
    
    class Config:
        from_attributes = True


class AgentsResponse(BaseModel):
    """Response model for agents ranking"""
    
    agents: List[AgentMetrics]
    total_agents: int
    period: dict  # { start: str, end: str }
    filters: dict  # { group: Optional[str], period_type: str }
    
    class Config:
        from_attributes = True


class AgentDetailResponse(BaseModel):
    """Detailed agent profile"""
    
    agent: AgentMetrics
    deals: List[dict]  # List of deals from /all-data filtered by agent
    zoom_meetings: List[dict]  # List of Zoom by CC records for this agent
    
    class Config:
        from_attributes = True
