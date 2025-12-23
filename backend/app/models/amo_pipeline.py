"""
AmoPipeline model - Pipeline data from AmoCRM
Stores all pipelines with metadata
"""
from sqlalchemy import Column, Integer, String, Boolean, DateTime, JSON, Index
from sqlalchemy.sql import func
from app.database import Base


class AmoPipeline(Base):
    """
    Pipeline model - mirrors AmoCRM pipelines
    Stores pipeline metadata and configuration
    """
    __tablename__ = "amo_pipelines"

    id = Column(Integer, primary_key=True, index=True, autoincrement=True)
    
    # External ID from AmoCRM (unique identifier)
    external_id = Column(Integer, unique=True, nullable=False, index=True)
    
    # Basic pipeline info
    name = Column(String, nullable=False)
    sort = Column(Integer, nullable=True)  # Sort order
    
    # Pipeline settings
    is_main = Column(Boolean, default=False, nullable=True)  # Is main pipeline
    is_unsorted_on = Column(Boolean, default=False, nullable=True)  # Is unsorted enabled
    is_archive = Column(Boolean, default=False, nullable=True)  # Is archived
    
    # Statuses count (for reference)
    statuses_count = Column(Integer, nullable=True)
    
    # Raw data from AmoCRM (includes embedded statuses)
    raw_data = Column(JSON, nullable=True)
    
    # Sync metadata
    last_synced_at = Column(DateTime(timezone=True), server_default=func.now(), onupdate=func.now(), nullable=False)
    sync_version = Column(Integer, default=1, nullable=False)
    
    # Indexes for performance
    __table_args__ = (
        Index('idx_pipeline_external_id', 'external_id'),
        Index('idx_pipeline_is_main', 'is_main'),
    )

    def __repr__(self):
        return f"<AmoPipeline(id={self.id}, external_id={self.external_id}, name='{self.name}')>"

