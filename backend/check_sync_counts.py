"""
Diagnostic script to check sync counts before/after synchronization
Shows absolute DB path, event/lead counts, and recent records
"""
import sqlite3
import os
from datetime import datetime

DB_PATH = os.path.join(os.path.dirname(__file__), "crm_analytics.db")

def check_counts():
    print("=" * 80)
    print("Sync Counts Diagnostic")
    print("=" * 80)
    
    print(f"\nCWD: {os.getcwd()}")
    print(f"DB: {os.path.abspath(DB_PATH)}")
    print(f"DB exists: {os.path.exists(DB_PATH)}")
    
    if not os.path.exists(DB_PATH):
        print("[ERROR] Database file not found!")
        return None
    
    conn = sqlite3.connect(DB_PATH)
    cur = conn.cursor()
    
    # Get all tables
    tables = cur.execute("SELECT name FROM sqlite_master WHERE type='table' ORDER BY name").fetchall()
    table_names = [t[0] for t in tables]
    print(f"\nTables in database: {', '.join(table_names)}")
    
    results = {}
    
    # 1. amo_events counts
    print("\n1. amo_events table:")
    print("-" * 80)
    try:
        events_count = cur.execute("SELECT COUNT(*) FROM amo_events").fetchone()[0]
        leads_in_events = cur.execute("SELECT COUNT(DISTINCT lead_id) FROM amo_events WHERE lead_id IS NOT NULL").fetchone()[0]
        event_ids_count = cur.execute("SELECT COUNT(DISTINCT event_id) FROM amo_events WHERE event_id IS NOT NULL").fetchone()[0]
        
        print(f"  Total Events: {events_count}")
        print(f"  Unique Leads (by lead_id): {leads_in_events}")
        print(f"  Unique event_id: {event_ids_count}")
        
        results['amo_events_count'] = events_count
        results['amo_events_leads'] = leads_in_events
        results['amo_events_event_ids'] = event_ids_count
        
        # Recent events
        try:
            recent = cur.execute("""
                SELECT date_created, event_type, lead_id 
                FROM amo_events 
                ORDER BY date_created DESC 
                LIMIT 5
            """).fetchall()
            if recent:
                print("\n  Recent 5 events:")
                for date, event_type, lead_id in recent:
                    print(f"    {date} | {event_type} | lead_id={lead_id}")
        except Exception as e:
            print(f"  [WARNING] Could not fetch recent events: {e}")
            
    except Exception as e:
        print(f"  [ERROR] Failed to query amo_events: {e}")
        results['amo_events_count'] = 0
        results['amo_events_leads'] = 0
    
    # 2. Check for leads table (amo_leads or similar)
    leads_table = None
    for table in table_names:
        if 'lead' in table.lower() and table != 'amo_events':
            leads_table = table
            break
    
    if leads_table:
        print(f"\n2. {leads_table} table:")
        print("-" * 80)
        try:
            leads_count = cur.execute(f"SELECT COUNT(*) FROM {leads_table}").fetchone()[0]
            unique_leads = cur.execute(f"SELECT COUNT(DISTINCT lead_id) FROM {leads_table} WHERE lead_id IS NOT NULL").fetchone()[0]
            
            print(f"  Total Records: {leads_count}")
            print(f"  Unique Leads: {unique_leads}")
            
            results[f'{leads_table}_count'] = leads_count
            results[f'{leads_table}_unique'] = unique_leads
        except Exception as e:
            print(f"  [ERROR] Failed to query {leads_table}: {e}")
    else:
        print("\n2. No separate leads table found (only amo_events)")
        results['leads_table'] = None
    
    # 3. Checkpoint status
    print("\n3. Checkpoint Status:")
    print("-" * 80)
    try:
        checkpoints = cur.execute("""
            SELECT sync_name, last_updated_at, updated_at 
            FROM sync_state 
            ORDER BY updated_at DESC 
            LIMIT 5
        """).fetchall()
        if checkpoints:
            print("  Latest Checkpoints:")
            for name, last, updated in checkpoints:
                print(f"    {name}: last_updated_at={last}, updated_at={updated}")
            results['checkpoints'] = len(checkpoints)
        else:
            print("  [INFO] No checkpoints found")
            results['checkpoints'] = 0
    except sqlite3.OperationalError as e:
        if "no such table" in str(e).lower():
            print("  [INFO] Table sync_state does not exist yet")
            results['checkpoints'] = 0
        else:
            print(f"  [ERROR] Failed to query sync_state: {e}")
            results['checkpoints'] = 0
    
    # 4. Data distribution by date
    print("\n4. Data Distribution by Date (last 10 days):")
    print("-" * 80)
    try:
        date_dist = cur.execute("""
            SELECT 
                strftime('%Y-%m-%d', date_created) as event_date, 
                COUNT(*) as event_count,
                COUNT(DISTINCT lead_id) as lead_count
            FROM amo_events
            GROUP BY event_date
            ORDER BY event_date DESC
            LIMIT 10
        """).fetchall()
        
        if date_dist:
            for date, events, leads in date_dist:
                print(f"  {date}: {events} events, {leads} leads")
        else:
            print("  No events found")
    except Exception as e:
        print(f"  [ERROR] Failed to query date distribution: {e}")
    
    # 5. Duplicate check
    print("\n5. Duplicate Check:")
    print("-" * 80)
    try:
        duplicates = cur.execute("""
            SELECT event_id, COUNT(*) as cnt 
            FROM amo_events 
            WHERE event_id IS NOT NULL 
            GROUP BY event_id 
            HAVING cnt > 1 
            LIMIT 20
        """).fetchall()
        
        if duplicates:
            print(f"  [WARNING] Found {len(duplicates)} duplicate event_ids:")
            for event_id, count in duplicates[:5]:
                print(f"    event_id={event_id}, count={count}")
            results['duplicates'] = len(duplicates)
        else:
            print("  [OK] No duplicates by event_id found")
            results['duplicates'] = 0
    except Exception as e:
        print(f"  [ERROR] Failed to check duplicates: {e}")
        results['duplicates'] = 0
    
    conn.close()
    
    print("\n" + "=" * 80)
    print("Check Complete")
    print("=" * 80)
    
    return results

if __name__ == "__main__":
    check_counts()

