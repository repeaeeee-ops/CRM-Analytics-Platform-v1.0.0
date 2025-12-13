"""
Deal model - Main deals/leads table
"""
from sqlalchemy import Column, Integer, String, Numeric, DateTime, ForeignKey
from sqlalchemy.orm import relationship
from sqlalchemy.sql import func
from app.database import Base


class Deal(Base):
    __tablename__ = "deals"

    id = Column(Integer, primary_key=True, index=True, autoincrement=True)
    external_id = Column(Integer, unique=True, nullable=False, index=True)  # amoCRM deal ID
    name = Column(String, nullable=False)
    status = Column(String, nullable=False)  # current status from amoCRM
    pipeline_id = Column(Integer, nullable=False)
    amount = Column(Numeric(precision=12, scale=2), nullable=True)  # deal amount
    expected_profit = Column(Numeric(precision=12, scale=2), nullable=True)  # calculated expected profit
    branch_id = Column(Integer, ForeignKey("branches.id", ondelete="CASCADE"), nullable=False)
    user_id = Column(Integer, ForeignKey("users.id", ondelete="CASCADE"), nullable=False)
    source_id = Column(Integer, ForeignKey("sources.id"), nullable=True)
    created_at = Column(DateTime(timezone=True), server_default=func.now(), nullable=False)
    updated_at = Column(DateTime(timezone=True), server_default=func.now(), onupdate=func.now(), nullable=False)

    # Relationships
    branch = relationship("Branch", back_populates="deals")
    user = relationship("User", back_populates="deals")
    source = relationship("Source", back_populates="deals")
    events = relationship("DealEvent", back_populates="deal", cascade="all, delete-orphan")

    def __repr__(self):
        return f"<Deal(id={self.id}, external_id={self.external_id}, name='{self.name}')>"

