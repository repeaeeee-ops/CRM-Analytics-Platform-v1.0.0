"""
Zoom Meetings Service
Generates report for Zoom meetings based on confirmed_zoom_by_cc
"""
from typing import List, Dict, Optional
from sqlalchemy.orm import Session
from sqlalchemy import text, func
from datetime import datetime
from loguru import logger


class ZoomMeetingsService:
    """Service for generating Zoom meetings report"""
    
    # Agent groups list (normalized)
    AGENT_GROUPS = [
        'Phuket-N', 'Phuket-Ru', 'Phuket-En', 'Padthai',
        'Ivan Dostoin Team', 'Иван Достоин Тим',
        'Онлайн Селлз', 'Online Sales',
        'Бали', 'Bali'
    ]
    
    def __init__(self, db: Session):
        self.db = db
    
    def get_zoom_meetings(
        self,
        limit: int = 200,
        offset: int = 0,
        month: Optional[int] = None
    ) -> Dict:
        """
        Get Zoom meetings report
        
        Args:
            limit: Maximum number of records to return
            offset: Number of records to skip
            month: Optional filter by month (1-12)
        
        Returns:
            Dictionary with meetings data and metadata
        """
        try:
            # Build SQL query using raw SQL for complex aggregation
            # SQLite compatible query
            
            agent_groups_str = "', '".join(self.AGENT_GROUPS)
            
            query = f"""
            WITH 
            -- Get all leads with confirmed zoom
            confirmed_zoom_leads AS (
                SELECT DISTINCT lead_id
                FROM amo_events
                WHERE lead_confirmed_zoom_by_cc = 'true'
                  AND lead_id IS NOT NULL
            ),
            
            -- Get first meeting_scheduled event for each lead (with agent group)
            first_meeting_scheduled_base AS (
                SELECT 
                    e.lead_id,
                    e.lead_responsible_user_id AS agent_id,
                    e.lead_responsible_user_name AS agent_name,
                    e.lead_responsible_user_group AS agent_group,
                    e.event_created_at AS transfer_datetime,
                    e.id AS event_id,
                    ROW_NUMBER() OVER (
                        PARTITION BY e.lead_id 
                        ORDER BY e.event_created_at ASC, e.id ASC
                    ) AS rn
                FROM amo_events e
                INNER JOIN confirmed_zoom_leads czl ON e.lead_id = czl.lead_id
                WHERE e.lead_meeting_is_scheduled = 1
                  AND e.lead_responsible_user_group IN ('{agent_groups_str}')
            ),
            first_meeting_scheduled AS (
                SELECT * FROM first_meeting_scheduled_base WHERE rn = 1
            ),
            
            -- Get all other agents (secondary agents) for meeting_scheduled
            -- Only agents with DIFFERENT agent_id (not just different event_id)
            secondary_agents_distinct AS (
                SELECT DISTINCT
                    e.lead_id,
                    e.lead_responsible_user_name || ' (' || COALESCE(e.lead_responsible_user_group, '') || ')' AS agent_info
                FROM amo_events e
                INNER JOIN confirmed_zoom_leads czl ON e.lead_id = czl.lead_id
                INNER JOIN first_meeting_scheduled fms ON e.lead_id = fms.lead_id
                WHERE e.lead_meeting_is_scheduled = 1
                  AND e.lead_responsible_user_group IN ('{agent_groups_str}')
                  AND e.lead_responsible_user_id != fms.agent_id
            ),
            secondary_agents AS (
                SELECT 
                    lead_id,
                    GROUP_CONCAT(agent_info, ', ') AS secondary_agents_list
                FROM secondary_agents_distinct
                GROUP BY lead_id
            ),
            
            -- Get first meeting_took_place event
            first_meeting_took_place AS (
                SELECT 
                    e.lead_id,
                    MIN(e.event_created_at) AS meeting_datetime,
                    MAX(e.lead_meeting_took_place) AS meeting_took_place_flag
                FROM amo_events e
                INNER JOIN confirmed_zoom_leads czl ON e.lead_id = czl.lead_id
                WHERE e.lead_meeting_took_place = 1
                GROUP BY e.lead_id
            ),
            
            -- Get current status (last record per lead)
            current_status_base AS (
                SELECT 
                    e.lead_id,
                    e.lead_status_name AS crm_status,
                    e.lead_updated_at,
                    ROW_NUMBER() OVER (
                        PARTITION BY e.lead_id 
                        ORDER BY e.lead_updated_at DESC, e.event_created_at DESC, e.id DESC
                    ) AS rn
                FROM amo_events e
                INNER JOIN confirmed_zoom_leads czl ON e.lead_id = czl.lead_id
            ),
            current_status AS (
                SELECT * FROM current_status_base WHERE rn = 1
            ),
            
            -- Get CC responsible user
            cc_responsible_base AS (
                SELECT 
                    e.lead_id,
                    e.lead_cc_responsible_user AS cc_responsible,
                    ROW_NUMBER() OVER (
                        PARTITION BY e.lead_id 
                        ORDER BY e.lead_updated_at DESC, e.id DESC
                    ) AS rn
                FROM amo_events e
                INNER JOIN confirmed_zoom_leads czl ON e.lead_id = czl.lead_id
                WHERE e.lead_confirmed_zoom_by_cc = 'true'
                  AND e.lead_cc_responsible_user IS NOT NULL
            ),
            cc_responsible AS (
                SELECT * FROM cc_responsible_base WHERE rn = 1
            ),
            
            -- Get lead basic info
            lead_info_base AS (
                SELECT 
                    e.lead_id,
                    e.lead_name,
                    e.lead_url,
                    ROW_NUMBER() OVER (
                        PARTITION BY e.lead_id 
                        ORDER BY e.lead_updated_at DESC, e.id DESC
                    ) AS rn
                FROM amo_events e
                INNER JOIN confirmed_zoom_leads czl ON e.lead_id = czl.lead_id
                WHERE e.lead_name IS NOT NULL
            ),
            lead_info AS (
                SELECT * FROM lead_info_base WHERE rn = 1
            ),
            
            -- Final result
            result AS (
                SELECT 
                    li.lead_id AS deal_id,
                    li.lead_name AS deal_name,
                    li.lead_url AS deal_link,
                    ccr.cc_responsible AS cc_responsible,
                    fms.agent_id AS responsible_agent_id,
                    fms.agent_name AS responsible_agent_name,
                    fms.agent_group AS agent_group,
                    COALESCE(sa.secondary_agents_list, '') AS secondary_agents,
                    fms.transfer_datetime AS transfer_datetime,
                    COALESCE(fmtp.meeting_took_place_flag, 0) AS meeting_took_place,
                    fmtp.meeting_datetime AS meeting_datetime,
                    cs.crm_status,
                    -- Calculate month and week from transfer_datetime
                    CAST(strftime('%m', datetime(fms.transfer_datetime, 'unixepoch')) AS INTEGER) AS month,
                    CAST(strftime('%W', datetime(fms.transfer_datetime, 'unixepoch')) AS INTEGER) AS week,
                    -- ISO week number (alternative)
                    CAST(strftime('%Y', datetime(fms.transfer_datetime, 'unixepoch')) AS INTEGER) * 100 + 
                         CAST(strftime('%W', datetime(fms.transfer_datetime, 'unixepoch')) AS INTEGER) AS year_week
                FROM confirmed_zoom_leads czl
                INNER JOIN lead_info li ON czl.lead_id = li.lead_id
                LEFT JOIN first_meeting_scheduled fms ON czl.lead_id = fms.lead_id
                LEFT JOIN secondary_agents sa ON czl.lead_id = sa.lead_id
                LEFT JOIN first_meeting_took_place fmtp ON czl.lead_id = fmtp.lead_id
                LEFT JOIN current_status cs ON czl.lead_id = cs.lead_id
                LEFT JOIN cc_responsible ccr ON czl.lead_id = ccr.lead_id
                WHERE fms.lead_id IS NOT NULL
            )
            
            SELECT * FROM result
            """
            
            # Add month filter if provided
            if month:
                query += f" WHERE month = {month}"
            
            # Add ordering and pagination
            query += " ORDER BY transfer_datetime DESC LIMIT :limit OFFSET :offset"
            
            # Execute query
            result = self.db.execute(
                text(query),
                {"limit": limit, "offset": offset}
            )
            
            rows = result.fetchall()
            
            # Get total count - use the same CTEs as main query
            count_query = f"""
            WITH 
            confirmed_zoom_leads AS (
                SELECT DISTINCT lead_id
                FROM amo_events
                WHERE lead_confirmed_zoom_by_cc = 'true'
                  AND lead_id IS NOT NULL
            ),
            first_meeting_scheduled_base AS (
                SELECT 
                    e.lead_id,
                    ROW_NUMBER() OVER (
                        PARTITION BY e.lead_id 
                        ORDER BY e.event_created_at ASC, e.id ASC
                    ) AS rn
                FROM amo_events e
                INNER JOIN confirmed_zoom_leads czl ON e.lead_id = czl.lead_id
                WHERE e.lead_meeting_is_scheduled = 1
                  AND e.lead_responsible_user_group IN ('{agent_groups_str}')
            ),
            first_meeting_scheduled AS (
                SELECT lead_id FROM first_meeting_scheduled_base WHERE rn = 1
            )
            SELECT COUNT(*) FROM first_meeting_scheduled
            """
            
            if month:
                # Add month filter to count query
                count_query = f"""
                WITH 
                confirmed_zoom_leads AS (
                    SELECT DISTINCT lead_id
                    FROM amo_events
                    WHERE lead_confirmed_zoom_by_cc = 'true'
                      AND lead_id IS NOT NULL
                ),
                first_meeting_scheduled_base AS (
                    SELECT 
                        e.lead_id,
                        CAST(strftime('%m', datetime(e.event_created_at, 'unixepoch')) AS INTEGER) AS month,
                        ROW_NUMBER() OVER (
                            PARTITION BY e.lead_id 
                            ORDER BY e.event_created_at ASC, e.id ASC
                        ) AS rn
                    FROM amo_events e
                    INNER JOIN confirmed_zoom_leads czl ON e.lead_id = czl.lead_id
                    WHERE e.lead_meeting_is_scheduled = 1
                      AND e.lead_responsible_user_group IN ('{agent_groups_str}')
                ),
                first_meeting_scheduled AS (
                    SELECT lead_id FROM first_meeting_scheduled_base WHERE rn = 1 AND month = {month}
                )
                SELECT COUNT(*) FROM first_meeting_scheduled
                """
            
            count_result = self.db.execute(text(count_query))
            total = count_result.scalar() or 0
            
            # Convert rows to dictionaries
            meetings = []
            for row in rows:
                meeting = {
                    "deal_id": row.deal_id,
                    "deal_name": row.deal_name,
                    "deal_link": row.deal_link,
                    "cc_responsible": row.cc_responsible or "",
                    "responsible_agent_id": row.responsible_agent_id,
                    "responsible_agent_name": row.responsible_agent_name or "",
                    "agent_group": row.agent_group or "",
                    "secondary_agents": row.secondary_agents or "",
                    "transfer_datetime": row.transfer_datetime,
                    "transfer_datetime_iso": datetime.fromtimestamp(row.transfer_datetime).isoformat() if row.transfer_datetime else None,
                    "meeting_took_place": bool(row.meeting_took_place),
                    "meeting_datetime": row.meeting_datetime,
                    "meeting_datetime_iso": datetime.fromtimestamp(row.meeting_datetime).isoformat() if row.meeting_datetime else None,
                    "crm_status": row.crm_status or "",
                    "month": row.month,
                    "week": row.week,
                    "year_week": row.year_week
                }
                meetings.append(meeting)
            
            return {
                "meetings": meetings,
                "total": total,
                "limit": limit,
                "offset": offset,
                "has_more": (offset + limit) < total
            }
            
        except Exception as e:
            logger.error(f"❌ Error getting zoom meetings: {e}", exc_info=True)
            raise

