-- SQL View for Zoom Meetings Report
-- Based on analysis in АНАЛИЗ_ДАННЫХ_ДЛЯ_ZOOM_ТАБЛИЦЫ.md
-- SQLite compatible

-- Agent groups list
-- Phuket-N, Phuket-Ru, Phuket-En, Padthai, Ivan Dostoin Team, Онлайн Селлз, Online Sales, Бали, Bali

-- Create view for zoom meetings
CREATE VIEW IF NOT EXISTS zoom_meetings_view AS
WITH 
-- Get all leads with confirmed zoom
confirmed_zoom_leads AS (
    SELECT DISTINCT lead_id
    FROM amo_events
    WHERE lead_confirmed_zoom_by_cc = 'true'
      AND lead_id IS NOT NULL
),

-- Get first meeting_scheduled event for each lead (with agent group)
first_meeting_scheduled AS (
    SELECT 
        e.lead_id,
        e.lead_responsible_user_id AS agent_id,
        e.lead_responsible_user_name AS agent_name,
        e.lead_responsible_user_group AS agent_group,
        e.event_created_at AS transfer_datetime,
        e.id AS event_id
    FROM amo_events e
    INNER JOIN confirmed_zoom_leads czl ON e.lead_id = czl.lead_id
    WHERE e.lead_meeting_is_scheduled = 1
      AND e.lead_responsible_user_group IN (
          'Phuket-N', 'Phuket-Ru', 'Phuket-En', 'Padthai', 
          'Ivan Dostoin Team', 'Иван Достоин Тим',
          'Онлайн Селлз', 'Online Sales',
          'Бали', 'Bali'
      )
    QUALIFY ROW_NUMBER() OVER (
        PARTITION BY e.lead_id 
        ORDER BY e.event_created_at ASC, e.id ASC
    ) = 1
),

-- Get all other agents (secondary agents) for meeting_scheduled
secondary_agents AS (
    SELECT 
        e.lead_id,
        GROUP_CONCAT(
            DISTINCT e.lead_responsible_user_name || ' (' || COALESCE(e.lead_responsible_user_group, '') || ')',
            ', '
        ) AS secondary_agents_list
    FROM amo_events e
    INNER JOIN confirmed_zoom_leads czl ON e.lead_id = czl.lead_id
    INNER JOIN first_meeting_scheduled fms ON e.lead_id = fms.lead_id
    WHERE e.lead_meeting_is_scheduled = 1
      AND e.lead_responsible_user_group IN (
          'Phuket-N', 'Phuket-Ru', 'Phuket-En', 'Padthai', 
          'Ivan Dostoin Team', 'Иван Достоин Тим',
          'Онлайн Селлз', 'Online Sales',
          'Бали', 'Bali'
      )
      AND (
          e.lead_responsible_user_id != fms.agent_id 
          OR e.id != fms.event_id
      )
    GROUP BY e.lead_id
),

-- Get first meeting_took_place event
first_meeting_took_place AS (
    SELECT 
        e.lead_id,
        e.event_created_at AS meeting_datetime,
        MAX(e.lead_meeting_took_place) AS meeting_took_place_flag
    FROM amo_events e
    INNER JOIN confirmed_zoom_leads czl ON e.lead_id = czl.lead_id
    WHERE e.lead_meeting_took_place = 1
    GROUP BY e.lead_id
    HAVING MIN(e.event_created_at) IS NOT NULL
),

-- Get current status (last record per lead)
current_status AS (
    SELECT 
        e.lead_id,
        e.lead_status_name AS crm_status,
        e.lead_updated_at
    FROM amo_events e
    INNER JOIN confirmed_zoom_leads czl ON e.lead_id = czl.lead_id
    QUALIFY ROW_NUMBER() OVER (
        PARTITION BY e.lead_id 
        ORDER BY e.lead_updated_at DESC, e.event_created_at DESC, e.id DESC
    ) = 1
),

-- Get CC responsible user
cc_responsible AS (
    SELECT 
        e.lead_id,
        e.lead_cc_responsible_user AS cc_responsible
    FROM amo_events e
    INNER JOIN confirmed_zoom_leads czl ON e.lead_id = czl.lead_id
    WHERE e.lead_confirmed_zoom_by_cc = 'true'
      AND e.lead_cc_responsible_user IS NOT NULL
    QUALIFY ROW_NUMBER() OVER (
        PARTITION BY e.lead_id 
        ORDER BY e.lead_updated_at DESC, e.id DESC
    ) = 1
),

-- Get lead basic info
lead_info AS (
    SELECT 
        e.lead_id,
        e.lead_name,
        e.lead_url
    FROM amo_events e
    INNER JOIN confirmed_zoom_leads czl ON e.lead_id = czl.lead_id
    WHERE e.lead_name IS NOT NULL
    QUALIFY ROW_NUMBER() OVER (
        PARTITION BY e.lead_id 
        ORDER BY e.lead_updated_at DESC, e.id DESC
    ) = 1
)

-- Final SELECT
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
WHERE fms.lead_id IS NOT NULL  -- Only leads with meeting_scheduled
ORDER BY fms.transfer_datetime DESC;

