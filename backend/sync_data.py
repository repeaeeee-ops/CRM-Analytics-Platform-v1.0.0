"""Quick data synchronization script"""
import asyncio
import sys
from datetime import datetime, timedelta
sys.path.insert(0, 'C:\\Users\\Desctop\\Desktop\\crm-analytics-platform\\backend')

from app.database import SessionLocal
from app.services.amo_auth_service import AmoAuthService
from app.services.amo_service import AmoService
from app.services.amo_events_service import AmoEventsService

async def sync_data():
    """Synchronize data from AmoCRM"""
    print("[START] Starting data synchronization...")
    
    db = SessionLocal()
    try:
        # Initialize services
        auth_service = AmoAuthService()
        amo_service = AmoService(auth_service)
        events_service = AmoEventsService(db, amo_service)
        
        # Sync data - last 30 days
        end_date = datetime.now()
        start_date = end_date - timedelta(days=30)
        
        print(f"[FETCH] Fetching data from {start_date.date()} to {end_date.date()}...")
        result = await events_service.sync_events_for_period(start_date, end_date)
        
        print("\n[SUCCESS] SYNCHRONIZATION COMPLETE!")
        print(f"[NEW] New events: {result.get('new', 0)}")
        print(f"[UPDATED] Updated events: {result.get('updated', 0)}")
        print(f"[TOTAL] Total processed: {result.get('total', 0)} events")
        
        return result
        
    except Exception as e:
        print(f"[ERROR] Error during synchronization: {e}")
        import traceback
        traceback.print_exc()
        return None
    finally:
        db.close()

if __name__ == "__main__":
    result = asyncio.run(sync_data())
    if result:
        print("\n[DONE] Check http://localhost:3000/all-data to see the data")
    else:
        print("\n[FAILED] Synchronization failed")

