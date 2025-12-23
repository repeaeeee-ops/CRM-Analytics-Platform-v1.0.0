"""
AmoNote model - Notes/events from AmoCRM
Stores all notes (events) for leads, contacts, companies
"""
from sqlalchemy import Column, Integer, String, Boolean, DateTime, JSON, Index, Text
from sqlalchemy.sql import func
from app.database import Base


class AmoNote(Base):
    """
    Note model - mirrors AmoCRM notes/events
    Stores all notes with full metadata
    """
    __tablename__ = "amo_notes"

    id = Column(Integer, primary_key=True, index=True, autoincrement=True)
    
    # External ID from AmoCRM (unique identifier)
    external_id = Column(Integer, unique=True, nullable=False, index=True)
    
    # Entity this note belongs to
    entity_id = Column(Integer, nullable=False, index=True)  # Lead/Contact/Company ID
    entity_type = Column(String, nullable=False, index=True)  # 'leads', 'contacts', 'companies'
    
    # Note type
    note_type = Column(String, nullable=False, index=True)  # 'common', 'call_in', 'call_out', 'lead_created', etc.
    
    # Note content
    text = Column(Text, nullable=True)  # Note text content
    
    # Creator info
    created_by = Column(Integer, nullable=True, index=True)
    created_by_name = Column(String, nullable=True)
    created_at = Column(Integer, nullable=True, index=True)  # Unix timestamp
    
    # Updated info
    updated_by = Column(Integer, nullable=True)
    updated_at = Column(Integer, nullable=True)
    
    # Additional params (for call notes, etc.)
    params = Column(JSON, nullable=True)  # Additional parameters (call duration, etc.)
    
    # Raw data from AmoCRM
    raw_data = Column(JSON, nullable=True)
    
    # Sync metadata
    last_synced_at = Column(DateTime(timezone=True), server_default=func.now(), onupdate=func.now(), nullable=False)
    sync_version = Column(Integer, default=1, nullable=False)
    
    # Indexes for performance
    __table_args__ = (
        Index('idx_note_external_id', 'external_id'),
        Index('idx_note_entity', 'entity_id', 'entity_type'),
        Index('idx_note_type', 'note_type'),
        Index('idx_note_created_at', 'created_at'),
        Index('idx_note_created_by', 'created_by'),
    )

    def __repr__(self):
        return f"<AmoNote(id={self.id}, external_id={self.external_id}, entity_type='{self.entity_type}', entity_id={self.entity_id}, note_type='{self.note_type}')>"

