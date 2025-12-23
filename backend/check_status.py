"""Simple script to check database status"""
import sys
sys.path.insert(0, 'C:\\Users\\Desctop\\Desktop\\crm-analytics-platform\\backend')

from app.database import SessionLocal
from sqlalchemy import text, func
from app.models.amo_event import AmoEvent

def check_status():
    """Check current database status"""
    db = SessionLocal()
    try:
        # Count total events
        total_events = db.query(func.count(AmoEvent.id)).scalar()
        
        # Count unique leads
        total_leads = db.query(func.count(func.distinct(AmoEvent.lead_id))).filter(
            AmoEvent.lead_id.isnot(None)
        ).scalar()
        
        # Get date range
        result = db.execute(text("""
            SELECT 
                MIN(date_created) as min_date,
                MAX(date_created) as max_date
            FROM amo_events
        """))
        row = result.fetchone()
        min_date = row[0] if row and row[0] else None
        max_date = row[1] if row and row[1] else None
        
        print("=" * 60)
        print("CURRENT DATABASE STATUS")
        print("=" * 60)
        print(f"Total Events: {total_events}")
        print(f"Unique Leads: {total_leads}")
        if min_date and max_date:
            if hasattr(min_date, 'date'):
                print(f"Date Range: {min_date.date()} to {max_date.date()}")
            else:
                print(f"Date Range: {min_date} to {max_date}")
        else:
            print("Date Range: No data")
        print("=" * 60)
        
        return {
            'total_events': total_events,
            'total_leads': total_leads,
            'min_date': min_date,
            'max_date': max_date
        }
    except Exception as e:
        print(f"ERROR: {e}")
        import traceback
        traceback.print_exc()
        return None
    finally:
        db.close()

if __name__ == "__main__":
    check_status()

