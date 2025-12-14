"""
Zoom by CC Service
Generates report for Zoom meetings by Call Center based on specific filtering logic
"""
from typing import List, Dict, Optional
from sqlalchemy.orm import Session
from sqlalchemy import func, and_, or_, case, text
from datetime import datetime
from loguru import logger

from app.models.amo_event import AmoEvent


class ZoomByCCService:
    """Service for generating Zoom by CC report"""
    
    # Agent groups for primary agent selection
    AGENT_GROUPS = [
        'Phuket-En',
        'Phuket-Ru', 
        'Pattaya',
        'Ivan Dostoin Team',
        'Online Sales',
        'Bali'
    ]
    
    def __init__(self, db: Session):
        self.db = db
        logger.info("📊 ZoomByCCService initialized")
    
    def get_zoom_by_cc(
        self,
        limit: int = 200,
        offset: int = 0,
        month: Optional[int] = None
    ) -> Dict:
        """
        Get Zoom by CC report
        
        Filters:
        - lead_confirmed_zoom_by_cc == true (or 'true' as string)
        - lead_status_name == 'meeting is scheduled'
        
        Args:
            limit: Maximum number of records to return
            offset: Number of records to skip
            month: Optional filter by month (1-12)
        
        Returns:
            Dictionary with zoom_by_cc data and metadata
        """
        try:
            logger.info(f"🔍 Getting Zoom by CC report: limit={limit}, offset={offset}, month={month}")
            
            # Base filter: lead_confirmed_zoom_by_cc == true AND lead_status_name == 'meeting is scheduled'
            base_filter = and_(
                or_(
                    AmoEvent.lead_confirmed_zoom_by_cc == True,
                    AmoEvent.lead_confirmed_zoom_by_cc == 'true',
                    AmoEvent.lead_confirmed_zoom_by_cc == 'True'
                ),
                AmoEvent.lead_status_name == 'meeting is scheduled',
                AmoEvent.lead_id.isnot(None)
            )
            
            # Get all events matching base filter
            base_events = self.db.query(AmoEvent).filter(base_filter).all()
            
            if not base_events:
                # Count events with each condition separately for diagnostics
                count_confirmed = self.db.query(func.count(AmoEvent.id)).filter(
                    or_(
                        AmoEvent.lead_confirmed_zoom_by_cc == True,
                        AmoEvent.lead_confirmed_zoom_by_cc == 'true',
                        AmoEvent.lead_confirmed_zoom_by_cc == 'True'
                    ),
                    AmoEvent.lead_id.isnot(None)
                ).scalar() or 0
                
                count_status = self.db.query(func.count(AmoEvent.id)).filter(
                    AmoEvent.lead_status_name == 'meeting is scheduled',
                    AmoEvent.lead_id.isnot(None)
                ).scalar() or 0
                
                logger.info("ℹ️ ZoomByCC: no events found matching BOTH filter conditions:")
                logger.info(f"   - Events with lead_confirmed_zoom_by_cc=true: {count_confirmed}")
                logger.info(f"   - Events with lead_status_name='meeting is scheduled': {count_status}")
                logger.info("ℹ️ ZoomByCC: Report is empty because there are no events with lead_status_name='meeting is scheduled' in the database")
                logger.info("ℹ️ ZoomByCC: This is expected if no leads are currently in 'meeting is scheduled' status")
                logger.info("ℹ️ ZoomByCC: Filter conditions are correct per TZ - no automatic adjustments made")
                return {
                    "meetings": [],
                    "total": 0,
                    "limit": limit,
                    "offset": offset,
                    "has_more": False
                }
            
            logger.info(f"📊 ZoomByCC: found {len(base_events)} events matching filter criteria:")
            logger.info(f"   - Filter: lead_confirmed_zoom_by_cc=true AND lead_status_name='meeting is scheduled'")
            
            # Group events by lead_id
            leads_dict: Dict[int, List[AmoEvent]] = {}
            for event in base_events:
                if event.lead_id not in leads_dict:
                    leads_dict[event.lead_id] = []
                leads_dict[event.lead_id].append(event)
            
            logger.info(f"📊 Found {len(leads_dict)} unique leads matching criteria")
            
            # Process each lead to build report
            results = []
            
            for lead_id, events in leads_dict.items():
                # Sort events by lead_updated_at to find first transfer (ascending - earliest first)
                events_sorted = sorted(events, key=lambda e: e.lead_updated_at or 0)
                
                # Find first agent from specified groups (agent_primary)
                # This is the first agent (by time) on meeting is scheduled stage from specified groups
                agent_primary = None
                agent_primary_id = None
                agent_primary_group = None
                transfer_time = None
                
                for event in events_sorted:
                    # Check if agent is from specified groups
                    if event.lead_responsible_user_group in self.AGENT_GROUPS:
                        agent_primary = event.lead_responsible_user_name
                        agent_primary_id = event.lead_responsible_user_id
                        agent_primary_group = event.lead_responsible_user_group
                        transfer_time = event.lead_updated_at
                        logger.debug(f"Found primary agent for lead {lead_id}: {agent_primary} ({agent_primary_group})")
                        break
                
                # If no primary agent found, skip this lead
                if not agent_primary:
                    logger.debug(f"Skipping lead {lead_id}: no primary agent from specified groups")
                    continue
                
                # Get CC responsible user - пользователь, который назначил встречу на этапе meeting is scheduled
                # Берем из события на этапе meeting is scheduled (по дате lead_updated_at)
                cc_responsible = None
                # Сортируем события по lead_updated_at и берем первое с заполненным lead_cc_responsible_user
                for event in events_sorted:
                    if event.lead_cc_responsible_user:
                        cc_responsible = event.lead_cc_responsible_user
                        break
                
                # Get secondary agents (all other agents on meeting is scheduled stage)
                # These are agents who were responsible on this stage, excluding agent_primary
                secondary_agents = []
                seen_agent_ids = set()
                if agent_primary_id:
                    seen_agent_ids.add(agent_primary_id)
                
                # Collect all unique agents from events (on meeting is scheduled stage)
                for event in events:
                    if (event.lead_responsible_user_id and 
                        event.lead_responsible_user_id not in seen_agent_ids and
                        event.lead_responsible_user_name):
                        agent_name = event.lead_responsible_user_name
                        agent_group = event.lead_responsible_user_group or ''
                        secondary_agents.append(f"{agent_name} ({agent_group})" if agent_group else agent_name)
                        seen_agent_ids.add(event.lead_responsible_user_id)
                
                # Check if meeting took place - проверяем, перешла ли сделка в этап meeting took place
                # Ищем события с lead_meeting_took_place = 1 для этого lead_id
                meeting_took_place = False
                meeting_date = None
                
                meeting_events = self.db.query(AmoEvent).filter(
                    and_(
                        AmoEvent.lead_id == lead_id,
                        AmoEvent.lead_meeting_took_place == 1
                    )
                ).order_by(AmoEvent.lead_updated_at.asc()).all()
                
                if meeting_events:
                    meeting_took_place = True
                    # Берем дату первого перехода в meeting took place
                    meeting_date = meeting_events[0].lead_updated_at
                
                # Get current status - последний по дате lead_updated_at статус сделки
                current_status_event = self.db.query(AmoEvent).filter(
                    AmoEvent.lead_id == lead_id
                ).order_by(AmoEvent.lead_updated_at.desc(), AmoEvent.id.desc()).first()
                
                current_status = current_status_event.lead_status_name if current_status_event else None
                
                # Get deal name and link from latest event
                latest_event = events_sorted[-1]
                deal_name = latest_event.lead_name
                deal_link = latest_event.lead_url
                
                # Calculate month and week from transfer_time
                month_num = None
                week_num = None
                
                if transfer_time:
                    try:
                        dt = datetime.fromtimestamp(transfer_time)
                        month_num = dt.month
                        # Calculate week number (ISO week)
                        week_num = dt.isocalendar()[1]
                    except (ValueError, OSError, OverflowError):
                        pass
                
                # Apply month filter if provided
                if month and month_num != month:
                    continue
                
                # Format ISO dates
                transfer_time_iso = None
                if transfer_time:
                    try:
                        transfer_time_iso = datetime.fromtimestamp(transfer_time).isoformat()
                    except (ValueError, OSError, OverflowError):
                        pass
                
                meeting_date_iso = None
                if meeting_date:
                    try:
                        meeting_date_iso = datetime.fromtimestamp(meeting_date).isoformat()
                    except (ValueError, OSError, OverflowError):
                        pass
                
                results.append({
                    "deal_id": lead_id,
                    "deal_name": deal_name,
                    "deal_link": deal_link,
                    "cc_responsible_user": cc_responsible,
                    "agent_primary": agent_primary,
                    "agent_primary_id": agent_primary_id,
                    "agent_secondary": ", ".join(secondary_agents) if secondary_agents else None,
                    "transfer_time_to_agent": transfer_time,
                    "transfer_time_to_agent_iso": transfer_time_iso,
                    "meeting": meeting_took_place,
                    "meeting_date": meeting_date,
                    "meeting_date_iso": meeting_date_iso,
                    "department": agent_primary_group,
                    "current_status": current_status,
                    "month": month_num,
                    "week": week_num
                })
            
            # Sort by transfer_time_to_agent descending
            results.sort(key=lambda x: x["transfer_time_to_agent"] or 0, reverse=True)
            
            # Apply pagination
            total = len(results)
            paginated_results = results[offset:offset + limit]
            
            logger.info(f"✅ ZoomByCC: report generated successfully")
            logger.info(f"   - Total leads processed: {len(leads_dict)}")
            logger.info(f"   - Leads with primary agent: {len(results)}")
            logger.info(f"   - Records in response: {len(paginated_results)} (total: {total})")
            
            return {
                "meetings": paginated_results,
                "total": total,
                "limit": limit,
                "offset": offset,
                "has_more": (offset + limit) < total
            }
            
        except Exception as e:
            logger.error(f"❌ Error getting zoom by CC report: {e}", exc_info=True)
            raise
