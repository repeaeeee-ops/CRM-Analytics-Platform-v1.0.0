"""
AmoStatus model - Status data from AmoCRM pipelines
Stores all statuses from all pipelines
"""
from sqlalchemy import Column, Integer, String, Boolean, DateTime, JSON, Index
from sqlalchemy.sql import func
from app.database import Base


class AmoStatus(Base):
    """
    Status model - mirrors AmoCRM statuses
    Stores status metadata from all pipelines
    """
    __tablename__ = "amo_statuses"

    id = Column(Integer, primary_key=True, index=True, autoincrement=True)
    
    # External ID from AmoCRM (unique identifier)
    external_id = Column(Integer, unique=True, nullable=False, index=True)
    
    # Pipeline relationship
    pipeline_id = Column(Integer, nullable=False, index=True)  # AmoCRM pipeline ID
    pipeline_name = Column(String, nullable=True)
    
    # Basic status info
    name = Column(String, nullable=False)
    sort = Column(Integer, nullable=True)  # Sort order within pipeline
    
    # Status settings
    is_editable = Column(Boolean, default=True, nullable=True)
    color = Column(String, nullable=True)  # Status color code
    
    # Status type (for special statuses like "Won", "Lost")
    type = Column(Integer, nullable=True)  # 0 = regular, 1 = won, 2 = lost
    
    # Raw data from AmoCRM
    raw_data = Column(JSON, nullable=True)
    
    # Sync metadata
    last_synced_at = Column(DateTime(timezone=True), server_default=func.now(), onupdate=func.now(), nullable=False)
    sync_version = Column(Integer, default=1, nullable=False)
    
    # Indexes for performance
    __table_args__ = (
        Index('idx_status_external_id', 'external_id'),
        Index('idx_status_pipeline', 'pipeline_id'),
        Index('idx_status_type', 'type'),
    )

    def __repr__(self):
        return f"<AmoStatus(id={self.id}, external_id={self.external_id}, name='{self.name}', pipeline_id={self.pipeline_id})>"

