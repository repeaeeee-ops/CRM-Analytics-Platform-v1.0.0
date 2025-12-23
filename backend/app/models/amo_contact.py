"""
AmoContact model - Full contact data from AmoCRM
Stores all contacts with custom fields and relationships
"""
from sqlalchemy import Column, Integer, String, Boolean, DateTime, JSON, Index, Text
from sqlalchemy.sql import func
from app.database import Base


class AmoContact(Base):
    """
    Contact model - mirrors AmoCRM contacts
    Stores all contact data including custom fields
    """
    __tablename__ = "amo_contacts"

    id = Column(Integer, primary_key=True, index=True, autoincrement=True)
    
    # External ID from AmoCRM (unique identifier)
    external_id = Column(Integer, unique=True, nullable=False, index=True)
    
    # Basic contact info
    name = Column(String, nullable=True)
    first_name = Column(String, nullable=True)
    last_name = Column(String, nullable=True)
    
    # Contact methods
    phone = Column(String, nullable=True)  # Primary phone (first from custom_fields)
    email = Column(String, nullable=True)  # Primary email (first from custom_fields)
    
    # All phones and emails (comma-separated)
    all_phones = Column(Text, nullable=True)
    all_emails = Column(Text, nullable=True)
    
    # Responsible user
    responsible_user_id = Column(Integer, nullable=True, index=True)
    responsible_user_name = Column(String, nullable=True)
    
    # Company relationship
    company_id = Column(Integer, nullable=True, index=True)  # AmoCRM company ID
    company_name = Column(String, nullable=True)
    
    # Timestamps
    created_at = Column(Integer, nullable=True)  # Unix timestamp from AmoCRM
    updated_at = Column(Integer, nullable=True, index=True)  # Unix timestamp from AmoCRM
    created_by = Column(Integer, nullable=True)
    updated_by = Column(Integer, nullable=True)
    
    # Custom fields (stored as JSON for flexibility)
    custom_fields_values = Column(JSON, nullable=True)
    
    # Raw data from AmoCRM (for debugging and future use)
    raw_data = Column(JSON, nullable=True)
    
    # Sync metadata
    last_synced_at = Column(DateTime(timezone=True), server_default=func.now(), onupdate=func.now(), nullable=False)
    sync_version = Column(Integer, default=1, nullable=False)  # For tracking sync iterations
    
    # Indexes for performance
    __table_args__ = (
        Index('idx_contact_external_id', 'external_id'),
        Index('idx_contact_responsible_user', 'responsible_user_id'),
        Index('idx_contact_company', 'company_id'),
        Index('idx_contact_updated_at', 'updated_at'),
    )

    def __repr__(self):
        return f"<AmoContact(id={self.id}, external_id={self.external_id}, name='{self.name}')>"

