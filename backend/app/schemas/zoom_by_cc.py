"""
Schema for Zoom by CC API response
"""
from typing import Optional
from pydantic import BaseModel


class ZoomByCCResponse(BaseModel):
    """Response model for Zoom by CC report"""
    
    # Basic deal info
    deal_id: int
    deal_name: Optional[str] = None
    deal_link: Optional[str] = None
    
    # CC Responsible user
    cc_responsible_user: Optional[str] = None
    
    # Agent primary - первый агент на этапе meeting is scheduled из указанных групп
    agent_primary: Optional[str] = None
    agent_primary_id: Optional[int] = None
    
    # Agent secondary - остальные агенты на этом этапе
    agent_secondary: Optional[str] = None
    
    # Transfer time to agent - дата и время передачи первому агенту
    transfer_time_to_agent: Optional[int] = None  # timestamp
    transfer_time_to_agent_iso: Optional[str] = None  # ISO format
    
    # Meeting - флаг True/False если сделка перешла в meeting took place
    meeting: bool = False
    
    # Meeting date - дата перехода в meeting took place
    meeting_date: Optional[int] = None  # timestamp
    meeting_date_iso: Optional[str] = None  # ISO format
    
    # Department - группа agent_primary
    department: Optional[str] = None
    
    # Current Status - последний статус сделки
    current_status: Optional[str] = None
    
    # Month - месяц по Transfer time to agent
    month: Optional[int] = None
    
    # Week - номер недели по Transfer time to agent
    week: Optional[int] = None
    
    class Config:
        from_attributes = True
