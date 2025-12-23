"""
AmoTask model - Tasks from AmoCRM
Stores all tasks for leads, contacts, companies
"""
from sqlalchemy import Column, Integer, String, Boolean, DateTime, JSON, Index, Text
from sqlalchemy.sql import func
from app.database import Base


class AmoTask(Base):
    """
    Task model - mirrors AmoCRM tasks
    Stores all tasks with full metadata
    """
    __tablename__ = "amo_tasks"

    id = Column(Integer, primary_key=True, index=True, autoincrement=True)
    
    # External ID from AmoCRM (unique identifier)
    external_id = Column(Integer, unique=True, nullable=False, index=True)
    
    # Entity this task belongs to
    entity_id = Column(Integer, nullable=False, index=True)  # Lead/Contact/Company ID
    entity_type = Column(String, nullable=False, index=True)  # 'leads', 'contacts', 'companies'
    
    # Task info
    task_type_id = Column(Integer, nullable=True)  # Task type ID
    text = Column(Text, nullable=True)  # Task description
    
    # Responsible user
    responsible_user_id = Column(Integer, nullable=True, index=True)
    responsible_user_name = Column(String, nullable=True)
    
    # Task status
    is_completed = Column(Boolean, default=False, nullable=True, index=True)
    result = Column(Text, nullable=True)  # Task result/outcome
    
    # Timestamps
    complete_till = Column(Integer, nullable=True, index=True)  # Unix timestamp - deadline
    created_at = Column(Integer, nullable=True, index=True)  # Unix timestamp
    updated_at = Column(Integer, nullable=True, index=True)  # Unix timestamp
    created_by = Column(Integer, nullable=True)
    updated_by = Column(Integer, nullable=True)
    
    # Raw data from AmoCRM
    raw_data = Column(JSON, nullable=True)
    
    # Sync metadata
    last_synced_at = Column(DateTime(timezone=True), server_default=func.now(), onupdate=func.now(), nullable=False)
    sync_version = Column(Integer, default=1, nullable=False)
    
    # Indexes for performance
    __table_args__ = (
        Index('idx_task_external_id', 'external_id'),
        Index('idx_task_entity', 'entity_id', 'entity_type'),
        Index('idx_task_responsible', 'responsible_user_id'),
        Index('idx_task_complete_till', 'complete_till'),
        Index('idx_task_is_completed', 'is_completed'),
    )

    def __repr__(self):
        return f"<AmoTask(id={self.id}, external_id={self.external_id}, entity_type='{self.entity_type}', entity_id={self.entity_id}, is_completed={self.is_completed})>"

