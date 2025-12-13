"""
DealEvent model - Basic deal status change events
"""
from sqlalchemy import Column, Integer, String, JSON, DateTime, ForeignKey, UniqueConstraint
from sqlalchemy.orm import relationship
from sqlalchemy.sql import func
from app.database import Base


class DealEvent(Base):
    __tablename__ = "deal_events"
    __table_args__ = (
        UniqueConstraint('deal_id', 'external_id', name='dealId_externalId'),
    )

    id = Column(Integer, primary_key=True, index=True, autoincrement=True)
    deal_id = Column(Integer, ForeignKey("deals.id", ondelete="CASCADE"), nullable=False)
    external_id = Column(Integer, nullable=False)  # ID события в amoCRM
    type = Column(String, nullable=False)  # created, status_changed, responsible_changed, deposit, payment
    value = Column(String, nullable=True)  # новые значения, если есть
    event_metadata = Column(JSON, nullable=True)  # сырые данные события (переименовано из metadata)
    created_at = Column(DateTime(timezone=True), server_default=func.now(), nullable=False)
    event_date = Column(DateTime(timezone=True), server_default=func.now(), nullable=False)  # когда событие произошло в amoCRM

    # Relationships
    deal = relationship("Deal", back_populates="events")

    def __repr__(self):
        return f"<DealEvent(id={self.id}, deal_id={self.deal_id}, type='{self.type}')>"

