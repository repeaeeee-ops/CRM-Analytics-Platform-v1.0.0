"""
Database models for CRM Analytics Platform
"""
from app.models.branch import Branch
from app.models.user import User
from app.models.source import Source
from app.models.deal import Deal
from app.models.deal_event import DealEvent
from app.models.amo_event import AmoEvent

__all__ = [
    "Branch",
    "User",
    "Source",
    "Deal",
    "DealEvent",
    "AmoEvent",
]

