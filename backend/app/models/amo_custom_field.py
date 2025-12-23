"""
AmoCustomField model - Custom field definitions from AmoCRM
Stores all custom fields metadata for all entity types
"""
from sqlalchemy import Column, Integer, String, Boolean, DateTime, JSON, Index
from sqlalchemy.sql import func
from app.database import Base


class AmoCustomField(Base):
    """
    CustomField model - mirrors AmoCRM custom field definitions
    Stores custom field metadata for leads, contacts, companies
    """
    __tablename__ = "amo_custom_fields"

    id = Column(Integer, primary_key=True, index=True, autoincrement=True)
    
    # External ID from AmoCRM (unique identifier)
    external_id = Column(Integer, unique=True, nullable=False, index=True)
    
    # Entity type this field belongs to
    entity_type = Column(String, nullable=False, index=True)  # 'leads', 'contacts', 'companies', 'customers'
    
    # Basic field info
    name = Column(String, nullable=False)
    code = Column(String, nullable=True)  # Field code (for system fields like PHONE, EMAIL)
    type = Column(String, nullable=False)  # Field type: text, numeric, date, select, multiselect, etc.
    sort = Column(Integer, nullable=True)  # Sort order
    
    # Field settings
    is_required = Column(Boolean, default=False, nullable=True)
    is_deletable = Column(Boolean, default=True, nullable=True)
    is_visible = Column(Boolean, default=True, nullable=True)
    is_api_only = Column(Boolean, default=False, nullable=True)
    
    # For select/multiselect fields - available options
    enums = Column(JSON, nullable=True)  # List of enum values with IDs
    
    # Raw data from AmoCRM
    raw_data = Column(JSON, nullable=True)
    
    # Sync metadata
    last_synced_at = Column(DateTime(timezone=True), server_default=func.now(), onupdate=func.now(), nullable=False)
    sync_version = Column(Integer, default=1, nullable=False)
    
    # Indexes for performance
    __table_args__ = (
        Index('idx_custom_field_external_id', 'external_id'),
        Index('idx_custom_field_entity_type', 'entity_type'),
        Index('idx_custom_field_code', 'code'),
    )

    def __repr__(self):
        return f"<AmoCustomField(id={self.id}, external_id={self.external_id}, name='{self.name}', entity_type='{self.entity_type}')>"

