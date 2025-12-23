"""
Monitor sync progress by checking database counts
"""
import sys
import time
from pathlib import Path
from datetime import datetime

# Add backend to path
backend_path = Path(__file__).parent
sys.path.insert(0, str(backend_path))

from app.database import get_db
from app.models.amo_event import AmoEvent
from sqlalchemy import func

def monitor_sync():
    """Monitor sync progress every 10 seconds"""
    print("="*80)
    print("МОНИТОРИНГ СИНХРОНИЗАЦИИ")
    print("="*80)
    print()
    
    db = next(get_db())
    try:
        last_events_count = None
        last_leads_count = None
        start_time = time.time()
        
        while True:
            try:
                # Get current counts
                events_count = db.query(func.count(AmoEvent.id)).scalar()
                leads_count = db.query(func.count(func.distinct(AmoEvent.lead_id))).filter(
                    AmoEvent.lead_id.isnot(None)
                ).scalar()
                
                current_time = datetime.now().strftime("%H:%M:%S")
                elapsed = time.time() - start_time
                
                # Calculate changes
                if last_events_count is not None:
                    events_delta = events_count - last_events_count
                    leads_delta = leads_count - last_leads_count
                    
                    if elapsed > 0:
                        events_per_sec = events_delta / 10.0  # Check every 10 seconds
                        leads_per_sec = leads_delta / 10.0
                    else:
                        events_per_sec = 0
                        leads_per_sec = 0
                    
                    print(f"[{current_time}] Events: {events_count} (+{events_delta}, {events_per_sec:.2f}/s) | Leads: {leads_count} (+{leads_delta}, {leads_per_sec:.2f}/s) | Elapsed: {elapsed/60:.1f}m")
                else:
                    print(f"[{current_time}] Events: {events_count} | Leads: {leads_count} | Starting monitoring...")
                
                last_events_count = events_count
                last_leads_count = leads_count
                
                time.sleep(10)
                
            except KeyboardInterrupt:
                print("\n\nМониторинг остановлен")
                break
            except Exception as e:
                print(f"\nОшибка мониторинга: {e}")
                time.sleep(10)
                
    finally:
        db.close()

if __name__ == "__main__":
    monitor_sync()

