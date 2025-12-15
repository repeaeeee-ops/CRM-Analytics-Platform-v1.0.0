"""
IBG Agents Service
Aggregates agent metrics from existing data (amo_events, Zoom by CC logic)
"""
from typing import Dict, List, Optional, Tuple
from datetime import datetime, timedelta
from sqlalchemy.orm import Session
from sqlalchemy import func, and_, or_, distinct
from loguru import logger

from app.models.amo_event import AmoEvent


class AgentsService:
    """Service for aggregating agent metrics and ranking"""
    
    # Agent groups (same as Zoom by CC)
    AGENT_GROUPS = [
        'Phuket-En',
        'Phuket-Ru', 
        'Pattaya',
        'Ivan Dostoin Team',
        'Online Sales',
        'Bali'
    ]
    
    # Final status IDs (won/lost)
    FINAL_STATUS_IDS = [142, 143]  # won, lost
    
    def __init__(self, db: Session):
        self.db = db
        logger.info("👥 AgentsService initialized")
    
    def _get_period_dates(self, period_type: str, start_date: Optional[str] = None, end_date: Optional[str] = None) -> Tuple[Optional[datetime], Optional[datetime]]:
        """Calculate start and end dates based on period type. Returns (None, None) for 'all' period."""
        now = datetime.now()
        
        if period_type == "all":
            # No date filter - use all available data
            return None, None
        elif period_type == "this_month":
            start = datetime(now.year, now.month, 1)
            end = now
        elif period_type == "last_month":
            if now.month == 1:
                start = datetime(now.year - 1, 12, 1)
                # Last day of December
                end = datetime(now.year - 1, 12, 31, 23, 59, 59)
            else:
                start = datetime(now.year, now.month - 1, 1)
                # Last day of previous month
                end = datetime(now.year, now.month, 1) - timedelta(seconds=1)
        elif period_type == "this_week":
            # Start of current week (Monday)
            days_since_monday = now.weekday()
            start = (now - timedelta(days=days_since_monday)).replace(hour=0, minute=0, second=0, microsecond=0)
            end = now
        elif period_type == "last_3_months":
            # Last 3 months - sliding window (90 days ago to today)
            start = now - timedelta(days=90)
            end = now
        elif period_type == "last_6_months":
            # Last 6 months - sliding window (180 days ago to today)
            start = now - timedelta(days=180)
            end = now
        elif period_type == "last_year":
            # Last 12 months - sliding window (365 days ago to today)
            start = now - timedelta(days=365)
            end = now
        elif period_type == "custom" and start_date and end_date:
            try:
                start = datetime.fromisoformat(start_date.replace('Z', '+00:00'))
                end = datetime.fromisoformat(end_date.replace('Z', '+00:00'))
            except:
                # Fallback to this month
                start = datetime(now.year, now.month, 1)
                end = now
        else:
            # Default: this month
            start = datetime(now.year, now.month, 1)
            end = now
        
        return start, end
    
    def _get_zoom_metrics_for_agent(self, agent_name: str, start_date: Optional[datetime], end_date: Optional[datetime]) -> Dict:
        """
        Get Zoom metrics for agent using Zoom by CC logic
        Returns: { zoom_scheduled, zoom_done, zoom_no_show, zoom_conversion }
        """
        try:
            # Base filter from Zoom by CC: lead_confirmed_zoom_by_cc == true AND lead_status_name == 'meeting is scheduled'
            base_filter = and_(
                or_(
                    AmoEvent.lead_confirmed_zoom_by_cc == True,
                    AmoEvent.lead_confirmed_zoom_by_cc == 'true',
                    AmoEvent.lead_confirmed_zoom_by_cc == 'True'
                ),
                AmoEvent.lead_status_name == 'meeting is scheduled',
                AmoEvent.lead_id.isnot(None)
            )
            
            # Add date filter only if dates are provided (not "all" period)
            if start_date is not None and end_date is not None:
                base_filter = and_(
                    base_filter,
                    AmoEvent.lead_updated_at >= start_date.timestamp(),
                    AmoEvent.lead_updated_at <= end_date.timestamp()
                )
            
            # Get all events matching base filter
            base_events = self.db.query(AmoEvent).filter(base_filter).all()
            
            if not base_events:
                return {
                    "zoom_scheduled": 0,
                    "zoom_done": 0,
                    "zoom_no_show": 0,
                    "zoom_conversion": 0.0
                }
            
            # Group by lead_id (same logic as Zoom by CC)
            leads_dict: Dict[int, List[AmoEvent]] = {}
            for event in base_events:
                if event.lead_id not in leads_dict:
                    leads_dict[event.lead_id] = []
                leads_dict[event.lead_id].append(event)
            
            # Count leads where agent is Agent primary
            zoom_scheduled = 0
            zoom_done = 0
            
            for lead_id, events in leads_dict.items():
                events_sorted = sorted(events, key=lambda e: e.lead_updated_at or 0)
                
                # Find first agent from specified groups (agent_primary logic from Zoom by CC)
                agent_primary = None
                for event in events_sorted:
                    if (event.lead_responsible_user_group in self.AGENT_GROUPS and
                        event.lead_responsible_user_name == agent_name):
                        agent_primary = event.lead_responsible_user_name
                        break
                
                if agent_primary == agent_name:
                    zoom_scheduled += 1
                    
                    # Check if meeting took place (lead_meeting_took_place == 1)
                    meeting_events = self.db.query(AmoEvent).filter(
                        and_(
                            AmoEvent.lead_id == lead_id,
                            AmoEvent.lead_meeting_took_place == 1
                        )
                    ).first()
                    
                    if meeting_events:
                        zoom_done += 1
            
            zoom_no_show = zoom_scheduled - zoom_done
            zoom_conversion = (zoom_done / zoom_scheduled * 100) if zoom_scheduled > 0 else 0.0
            
            return {
                "zoom_scheduled": zoom_scheduled,
                "zoom_done": zoom_done,
                "zoom_no_show": zoom_no_show,
                "zoom_conversion": round(zoom_conversion, 2)
            }
        except Exception as e:
            logger.error(f"Error getting zoom metrics for agent {agent_name}: {e}", exc_info=True)
            return {
                "zoom_scheduled": 0,
                "zoom_done": 0,
                "zoom_no_show": 0,
                "zoom_conversion": 0.0
            }
    
    def _get_deal_metrics_for_agent(self, agent_name: str, agent_group: Optional[str], start_date: Optional[datetime], end_date: Optional[datetime]) -> Dict:
        """
        Get deal metrics for agent from amo_events
        Returns: { total_leads, closed_leads, in_work }
        """
        try:
            # Filter by period and agent
            period_filter = and_(
                AmoEvent.lead_id.isnot(None),
                AmoEvent.lead_responsible_user_name == agent_name
            )
            
            # Add date filter only if dates are provided (not "all" period)
            if start_date is not None and end_date is not None:
                period_filter = and_(
                    period_filter,
                    AmoEvent.lead_updated_at >= start_date.timestamp(),
                    AmoEvent.lead_updated_at <= end_date.timestamp()
                )
            
            if agent_group:
                period_filter = and_(period_filter, AmoEvent.lead_responsible_user_group == agent_group)
            
            # Total leads: unique lead_id count
            total_leads = self.db.query(func.count(distinct(AmoEvent.lead_id))).filter(
                period_filter
            ).scalar() or 0
            
            # Get all unique lead_ids for this agent in period
            lead_ids = self.db.query(distinct(AmoEvent.lead_id)).filter(
                period_filter
            ).all()
            
            lead_ids_list = [lid[0] for lid in lead_ids if lid[0] is not None]
            
            if not lead_ids_list:
                return {
                    "total_leads": 0,
                    "closed_leads": 0,
                    "in_work": 0
                }
            
            # For each lead, get last event to determine status
            closed_leads = 0
            in_work = 0
            
            for lead_id in lead_ids_list:
                # Get last event for this lead (by lead_updated_at)
                last_event = self.db.query(AmoEvent).filter(
                    AmoEvent.lead_id == lead_id
                ).order_by(AmoEvent.lead_updated_at.desc(), AmoEvent.id.desc()).first()
                
                if not last_event:
                    continue
                
                # Check if agent is responsible in last event
                if last_event.lead_responsible_user_name != agent_name:
                    continue
                
                # Check if final status (won/lost)
                if last_event.lead_status_id in self.FINAL_STATUS_IDS:
                    closed_leads += 1
                else:
                    in_work += 1
            
            return {
                "total_leads": total_leads,
                "closed_leads": closed_leads,
                "in_work": in_work
            }
        except Exception as e:
            logger.error(f"Error getting deal metrics for agent {agent_name}: {e}", exc_info=True)
            return {
                "total_leads": 0,
                "closed_leads": 0,
                "in_work": 0
            }
    
    def get_agents_ranking(
        self,
        period_type: str = "this_month",
        start_date: Optional[str] = None,
        end_date: Optional[str] = None,
        group_filter: Optional[str] = None
    ) -> Dict:
        """
        Get agents ranking with metrics
        
        Args:
            period_type: "this_month", "last_month", "this_week", "custom"
            start_date: ISO format string (for custom period)
            end_date: ISO format string (for custom period)
            group_filter: Optional agent group filter
        
        Returns:
            Dictionary with agents list, sorted by zoom_done (descending)
        """
        try:
            logger.info(f"🔍 Getting agents ranking: period={period_type}, group={group_filter}")
            
            # Calculate period dates
            start_dt, end_dt = self._get_period_dates(period_type, start_date, end_date)
            
            if start_dt is None or end_dt is None:
                logger.info(f"📅 Period: ALL DATA (no date filter)")
            else:
                logger.info(f"📅 Period: {start_dt.isoformat()} to {end_dt.isoformat()}")
            
            # Get all unique agents from amo_events in period
            # Filter by agent groups if specified
            agent_filter = and_(
                AmoEvent.lead_responsible_user_name.isnot(None),
                AmoEvent.lead_responsible_user_name != '',
                AmoEvent.lead_id.isnot(None)
            )
            
            # Add date filter only if period is not "all"
            if start_dt is not None and end_dt is not None:
                agent_filter = and_(
                    agent_filter,
                    AmoEvent.lead_updated_at >= start_dt.timestamp(),
                    AmoEvent.lead_updated_at <= end_dt.timestamp()
                )
            
            if group_filter:
                agent_filter = and_(agent_filter, AmoEvent.lead_responsible_user_group == group_filter)
            else:
                # Show all agents except system users (Admin IBG)
                # Filter by groups is applied only for Zoom metrics calculation
                agent_filter = and_(
                    agent_filter,
                    AmoEvent.lead_responsible_user_name != 'Admin IBG'
                )
            
            # Get unique agents with their groups
            agent_data = self.db.query(
                distinct(AmoEvent.lead_responsible_user_name),
                AmoEvent.lead_responsible_user_id,
                AmoEvent.lead_responsible_user_group
            ).filter(agent_filter).all()
            
            if not agent_data:
                logger.info("ℹ️ No agents found in period")
                return {
                    "agents": [],
                    "total_agents": 0,
                    "period": {
                        "start": start_dt.isoformat() if start_dt is not None else None,
                        "end": end_dt.isoformat() if end_dt is not None else None
                    },
                    "filters": {
                        "group": group_filter,
                        "period_type": period_type
                    }
                }
            
            logger.info(f"📊 Found {len(agent_data)} unique agents")
            
            # Calculate metrics for each agent
            agents_list = []
            
            for agent_name, agent_id, agent_group in agent_data:
                if not agent_name:
                    continue
                # Skip system users
                if agent_name == "Admin IBG" or agent_name.lower() in ['admin', 'system']:
                    continue
                
                try:
                    # Get Zoom metrics (pass None for dates if period is "all")
                    zoom_metrics = self._get_zoom_metrics_for_agent(agent_name, start_dt, end_dt)
                    
                    # Get deal metrics (pass None for dates if period is "all")
                    deal_metrics = self._get_deal_metrics_for_agent(agent_name, agent_group, start_dt, end_dt)
                    
                    # Calculate zoom_score (primary ranking metric = zoom_done)
                    zoom_score = zoom_metrics["zoom_done"]
                    
                    agents_list.append({
                        "agent_name": agent_name,
                        "agent_id": agent_id,
                        "agent_group": agent_group,
                        "zoom_scheduled": zoom_metrics["zoom_scheduled"],
                        "zoom_done": zoom_metrics["zoom_done"],
                        "zoom_no_show": zoom_metrics["zoom_no_show"],
                        "zoom_conversion": zoom_metrics["zoom_conversion"],
                        "total_leads": deal_metrics["total_leads"],
                        "closed_leads": deal_metrics["closed_leads"],
                        "in_work": deal_metrics["in_work"],
                        "zoom_score": zoom_score
                    })
                except Exception as e:
                    logger.error(f"❌ Error calculating metrics for agent {agent_name}: {e}", exc_info=True)
                    # Still add agent with zero metrics rather than skipping
                    agents_list.append({
                        "agent_name": agent_name,
                        "agent_id": agent_id,
                        "agent_group": agent_group,
                        "zoom_scheduled": 0,
                        "zoom_done": 0,
                        "zoom_no_show": 0,
                        "zoom_conversion": 0.0,
                        "total_leads": 0,
                        "closed_leads": 0,
                        "in_work": 0,
                        "zoom_score": 0
                    })
            
            # Sort by zoom_score (descending), then by zoom_conversion, then by closed_leads
            agents_list.sort(key=lambda x: (
                -x["zoom_score"],
                -x["zoom_conversion"],
                -x["closed_leads"]
            ))
            
            logger.info(f"✅ Agents ranking generated: {len(agents_list)} agents")
            
            return {
                "agents": agents_list,
                "total_agents": len(agents_list),
                "period": {
                    "start": start_dt.isoformat() if start_dt is not None else None,
                    "end": end_dt.isoformat() if end_dt is not None else None
                },
                "filters": {
                    "group": group_filter,
                    "period_type": period_type
                }
            }
        except Exception as e:
            logger.error(f"❌ Error getting agents ranking: {e}", exc_info=True)
            raise
    
    def get_agent_detail(self, agent_name: str, period_type: str = "this_month", start_date: Optional[str] = None, end_date: Optional[str] = None) -> Dict:
        """
        Get detailed agent profile with deals and zoom meetings
        
        Args:
            agent_name: Agent name
            period_type: Period type
            start_date: Optional start date
            end_date: Optional end date
        
        Returns:
            Dictionary with agent metrics, deals list, and zoom meetings
        """
        try:
            logger.info(f"🔍 Getting agent detail: {agent_name}")
            
            # Calculate period dates
            start_dt, end_dt = self._get_period_dates(period_type, start_date, end_date)
            
            # Get agent group
            agent_event = self.db.query(AmoEvent).filter(
                AmoEvent.lead_responsible_user_name == agent_name
            ).first()
            
            agent_group = agent_event.lead_responsible_user_group if agent_event else None
            
            # Get metrics
            zoom_metrics = self._get_zoom_metrics_for_agent(agent_name, start_dt, end_dt)
            deal_metrics = self._get_deal_metrics_for_agent(agent_name, agent_group, start_dt, end_dt)
            
            agent_data = {
                "agent_name": agent_name,
                "agent_id": agent_event.lead_responsible_user_id if agent_event else None,
                "agent_group": agent_group,
                "zoom_scheduled": zoom_metrics["zoom_scheduled"],
                "zoom_done": zoom_metrics["zoom_done"],
                "zoom_no_show": zoom_metrics["zoom_no_show"],
                "zoom_conversion": zoom_metrics["zoom_conversion"],
                "total_leads": deal_metrics["total_leads"],
                "closed_leads": deal_metrics["closed_leads"],
                "in_work": deal_metrics["in_work"],
                "zoom_score": zoom_metrics["zoom_done"]
            }
            
            # Get deals (filtered amo_events by agent)
            deals_filter = and_(
                AmoEvent.lead_responsible_user_name == agent_name,
                AmoEvent.lead_id.isnot(None)
            )
            
            # Add date filter only if dates are provided
            if start_dt is not None and end_dt is not None:
                deals_filter = and_(
                    deals_filter,
                    AmoEvent.lead_updated_at >= start_dt.timestamp(),
                    AmoEvent.lead_updated_at <= end_dt.timestamp()
                )
            
            deals_events = self.db.query(AmoEvent).filter(deals_filter).order_by(
                AmoEvent.lead_updated_at.desc()
            ).limit(500).all()
            
            # Get unique leads and format
            deals_dict = {}
            for event in deals_events:
                if event.lead_id not in deals_dict:
                    # Check if this lead has meeting took place
                    meeting_event = self.db.query(AmoEvent).filter(
                        and_(
                            AmoEvent.lead_id == event.lead_id,
                            AmoEvent.lead_meeting_took_place == 1
                        )
                    ).first()
                    
                    deals_dict[event.lead_id] = {
                        "lead_id": event.lead_id,
                        "lead_name": event.lead_name,
                        "lead_url": event.lead_url,
                        "lead_status_name": event.lead_status_name,
                        "lead_created_at": event.lead_created_at,
                        "lead_updated_at": event.lead_updated_at,
                        "lead_price": event.lead_price,
                        "has_zoom_meeting": bool(meeting_event)
                    }
            
            deals_list = list(deals_dict.values())
            
            # Get Zoom meetings (from Zoom by CC logic, filtered by agent)
            zoom_meetings = []
            
            base_filter = and_(
                or_(
                    AmoEvent.lead_confirmed_zoom_by_cc == True,
                    AmoEvent.lead_confirmed_zoom_by_cc == 'true',
                    AmoEvent.lead_confirmed_zoom_by_cc == 'True'
                ),
                AmoEvent.lead_status_name == 'meeting is scheduled',
                AmoEvent.lead_id.isnot(None)
            )
            
            # Add date filter only if dates are provided
            if start_dt is not None and end_dt is not None:
                base_filter = and_(
                    base_filter,
                    AmoEvent.lead_updated_at >= start_dt.timestamp(),
                    AmoEvent.lead_updated_at <= end_dt.timestamp()
                )
            
            base_events = self.db.query(AmoEvent).filter(base_filter).all()
            
            if base_events:
                leads_dict: Dict[int, List[AmoEvent]] = {}
                for event in base_events:
                    if event.lead_id not in leads_dict:
                        leads_dict[event.lead_id] = []
                    leads_dict[event.lead_id].append(event)
                
                for lead_id, events in leads_dict.items():
                    events_sorted = sorted(events, key=lambda e: e.lead_updated_at or 0)
                    
                    # Check if this agent is agent_primary
                    agent_primary = None
                    for event in events_sorted:
                        if (event.lead_responsible_user_group in self.AGENT_GROUPS and
                            event.lead_responsible_user_name == agent_name):
                            agent_primary = event.lead_responsible_user_name
                            break
                    
                    if agent_primary == agent_name:
                        # Check if meeting took place
                        meeting_events = self.db.query(AmoEvent).filter(
                            and_(
                                AmoEvent.lead_id == lead_id,
                                AmoEvent.lead_meeting_took_place == 1
                            )
                        ).first()
                        
                        latest_event = events_sorted[-1]
                        zoom_meetings.append({
                            "deal_id": lead_id,
                            "deal_name": latest_event.lead_name,
                            "deal_link": latest_event.lead_url,
                            "meeting": bool(meeting_events),
                            "transfer_time": events_sorted[0].lead_updated_at if events_sorted else None
                        })
            
            logger.info(f"✅ Agent detail generated: {len(deals_list)} deals, {len(zoom_meetings)} zoom meetings")
            
            return {
                "agent": agent_data,
                "deals": deals_list,
                "zoom_meetings": zoom_meetings
            }
        except Exception as e:
            logger.error(f"❌ Error getting agent detail: {e}", exc_info=True)
            raise
