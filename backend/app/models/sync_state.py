"""
SyncState model - Checkpoint tracking for sync operations
Allows resuming sync from last checkpoint after interruption
"""
from sqlalchemy import Column, String, DateTime, Text
from sqlalchemy.sql import func
from app.database import Base


class SyncState(Base):
    """
    Tracks sync progress for resumable synchronization
    """
    __tablename__ = "sync_state"
    
    sync_name = Column(String, primary_key=True, nullable=False, index=True)
    """Unique identifier for sync operation (e.g., 'amo_events_full', 'amo_events_incremental')"""
    
    last_updated_at = Column(DateTime(timezone=True), nullable=True)
    """Last timestamp processed (for date-based syncs)"""
    
    last_cursor = Column(Text, nullable=True)
    """Last cursor/offset processed (for cursor-based syncs)"""
    
    updated_at = Column(DateTime(timezone=True), server_default=func.now(), onupdate=func.now(), nullable=False)
    """When this checkpoint was last updated"""
    
    def __repr__(self):
        return f"<SyncState(sync_name='{self.sync_name}', last_updated_at={self.last_updated_at}, last_cursor={self.last_cursor})>"

