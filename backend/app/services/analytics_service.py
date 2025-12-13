"""
Analytics Service - Core analytics and reporting
Simplified Python version of the TypeScript analytics service
"""
from typing import Dict, List, Optional, Any
from datetime import datetime
from loguru import logger
from sqlalchemy.orm import Session
from sqlalchemy import func, and_
from decimal import Decimal

from app.models.amo_event import AmoEvent


class AnalyticsService:
    """
    Main analytics service for dashboard metrics
    - Revenue calculations
    - Conversion rates
    - Funnel analysis
    - Manager performance
    """

    def __init__(self, db: Session):
        self.db = db
        self.profit_margin = 0.03
        logger.info("📊 AnalyticsService initialized")

    def get_events_in_range(self, start_date: datetime, end_date: datetime) -> List[AmoEvent]:
        """Get all events in date range"""
        return self.db.query(AmoEvent).filter(
            and_(
                AmoEvent.date_created >= start_date,
                AmoEvent.date_created <= end_date
            )
        ).all()

    def calculate_funnel(self, start_date: datetime, end_date: datetime) -> Dict:
        """
        Calculate conversion funnel
        """
        try:
            # Get unique leads by stage
            total_leads = self.db.query(func.count(func.distinct(AmoEvent.lead_id))).filter(
                and_(
                    AmoEvent.date_created >= start_date,
                    AmoEvent.date_created <= end_date,
                    AmoEvent.lead_id.isnot(None)
                )
            ).scalar() or 0

            qualified = self.db.query(func.count(func.distinct(AmoEvent.lead_id))).filter(
                and_(
                    AmoEvent.date_created >= start_date,
                    AmoEvent.date_created <= end_date,
                    AmoEvent.lead_qualified >= 1,
                    AmoEvent.lead_id.isnot(None)
                )
            ).scalar() or 0

            meetings = self.db.query(func.count(func.distinct(AmoEvent.lead_id))).filter(
                and_(
                    AmoEvent.date_created >= start_date,
                    AmoEvent.date_created <= end_date,
                    AmoEvent.lead_meeting_is_scheduled >= 1,
                    AmoEvent.lead_id.isnot(None)
                )
            ).scalar() or 0

            deposits = self.db.query(func.count(func.distinct(AmoEvent.lead_id))).filter(
                and_(
                    AmoEvent.date_created >= start_date,
                    AmoEvent.date_created <= end_date,
                    AmoEvent.lead_deposit >= 1,
                    AmoEvent.lead_id.isnot(None)
                )
            ).scalar() or 0

            return {
                'total_leads': total_leads,
                'qualified': qualified,
                'meetings': meetings,
                'deposits': deposits,
            }
        except Exception as e:
            logger.error(f"Error calculating funnel: {e}")
            return {
                'total_leads': 0,
                'qualified': 0,
                'meetings': 0,
                'deposits': 0,
            }

    def get_analytics_summary(self, start_date: datetime, end_date: datetime) -> Dict:
        """
        Get comprehensive analytics summary
        """
        try:
            funnel = self.calculate_funnel(start_date, end_date)
            
            # Get events by type
            events_by_type = self.db.query(
                AmoEvent.event_type,
                func.count(AmoEvent.id).label('count')
            ).filter(
                and_(
                    AmoEvent.date_created >= start_date,
                    AmoEvent.date_created <= end_date
                )
            ).group_by(AmoEvent.event_type).all()

            # Get top markets
            markets = self.db.query(
                AmoEvent.lead_market_request,
                func.count(func.distinct(AmoEvent.lead_id)).label('count')
            ).filter(
                and_(
                    AmoEvent.date_created >= start_date,
                    AmoEvent.date_created <= end_date,
                    AmoEvent.lead_market_request.isnot(None),
                    AmoEvent.lead_id.isnot(None)
                )
            ).group_by(AmoEvent.lead_market_request).order_by(func.count(func.distinct(AmoEvent.lead_id)).desc()).limit(10).all()

            # Get top property types
            property_types = self.db.query(
                AmoEvent.lead_property_type,
                func.count(func.distinct(AmoEvent.lead_id)).label('count')
            ).filter(
                and_(
                    AmoEvent.date_created >= start_date,
                    AmoEvent.date_created <= end_date,
                    AmoEvent.lead_property_type.isnot(None),
                    AmoEvent.lead_id.isnot(None)
                )
            ).group_by(AmoEvent.lead_property_type).order_by(func.count(func.distinct(AmoEvent.lead_id)).desc()).limit(10).all()

            # Get decline reasons
            decline_reasons = self.db.query(
                AmoEvent.lead_decline_reason,
                func.count(AmoEvent.lead_id).label('count')
            ).filter(
                and_(
                    AmoEvent.date_created >= start_date,
                    AmoEvent.date_created <= end_date,
                    AmoEvent.lead_decline_reason.isnot(None)
                )
            ).group_by(AmoEvent.lead_decline_reason).order_by(func.count(AmoEvent.lead_id).desc()).limit(10).all()

            return {
                'period': {
                    'start': start_date.isoformat(),
                    'end': end_date.isoformat()
                },
                'funnel': funnel,
                'events_by_type': [
                    {'type': et[0] or 'unknown', 'count': et[1]}
                    for et in events_by_type
                ],
                'markets': [
                    {'market': m[0], 'count': m[1]}
                    for m in markets
                ],
                'property_types': [
                    {'type': pt[0], 'count': pt[1]}
                    for pt in property_types
                ],
                'decline_reasons': [
                    {'reason': dr[0], 'count': dr[1]}
                    for dr in decline_reasons
                ],
            }
        except Exception as e:
            logger.error(f"Error getting analytics summary: {e}")
            return {
                'period': {
                    'start': start_date.isoformat(),
                    'end': end_date.isoformat()
                },
                'error': str(e)
            }

    def get_manager_performance(self, start_date: datetime, end_date: datetime) -> List[Dict]:
        """Get manager performance metrics"""
        try:
            managers = self.db.query(
                AmoEvent.lead_responsible_user_name,
                func.count(func.distinct(AmoEvent.lead_id)).label('total_leads'),
                func.sum(AmoEvent.lead_qualified).label('qualified_leads'),
                func.sum(AmoEvent.lead_deposit).label('deposits'),
                func.sum(AmoEvent.commission).label('total_commission')
            ).filter(
                and_(
                    AmoEvent.date_created >= start_date,
                    AmoEvent.date_created <= end_date,
                    AmoEvent.lead_responsible_user_name.isnot(None)
                )
            ).group_by(AmoEvent.lead_responsible_user_name).all()

            return [
                {
                    'manager': m[0],
                    'total_leads': m[1],
                    'qualified_leads': int(m[2]) if m[2] else 0,
                    'deposits': int(m[3]) if m[3] else 0,
                    'total_commission': float(m[4]) if m[4] else 0.0
                }
                for m in managers
            ]
        except Exception as e:
            logger.error(f"Error getting manager performance: {e}")
            return []

