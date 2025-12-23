"""Синхронизация исторического периода (2022-08-24 → 2025-06-17)"""
import sys
import os
from pathlib import Path
import asyncio
import time
from datetime import datetime, timedelta
from zoneinfo import ZoneInfo

# Fix Windows console encoding
if sys.platform == 'win32':
    import io
    sys.stdout = io.TextIOWrapper(sys.stdout.buffer, encoding='utf-8', errors='replace')
    sys.stderr = io.TextIOWrapper(sys.stderr.buffer, encoding='utf-8', errors='replace')

# Add backend to path
backend_path = Path(__file__).parent
sys.path.insert(0, str(backend_path))

from app.database import get_db, init_db
from app.services.amo_auth_service import AmoAuthService
from app.services.amo_service import AmoService
from app.services.amo_events_service import AmoEventsService
from app.services.sync_utils import RateLimiter
from app.models.amo_event import AmoEvent
from sqlalchemy import func

async def sync_historical_period():
    """Синхронизация исторического периода"""
    print("="*80)
    print("СИНХРОНИЗАЦИЯ ИСТОРИЧЕСКОГО ПЕРИОДА")
    print("="*80)
    print()
    
    # Initialize database
    init_db()
    db = next(get_db())
    
    try:
        # Get initial counts
        initial_events = db.query(func.count(AmoEvent.id)).scalar()
        initial_leads = db.query(func.count(func.distinct(AmoEvent.lead_id))).filter(AmoEvent.lead_id.isnot(None)).scalar()
        
        print(f"Начальное состояние БД:")
        print(f"  Events: {initial_events:,}")
        print(f"  Leads: {initial_leads:,}")
        print()
        
        # Create services
        auth_service = AmoAuthService()
        rate_limiter = RateLimiter(rps=50.0)
        amo_service = AmoService(auth_service, rate_limiter=rate_limiter, concurrency=25)
        events_service = AmoEventsService(db, amo_service, batch_size=5000, use_queue_writer=True)
        
        # Historical period: 2022-08-24 → 2025-06-17
        earliest_date = datetime(2022, 8, 24, 0, 0, 0, tzinfo=ZoneInfo('UTC'))
        end_date = datetime(2025, 6, 17, 23, 59, 59, tzinfo=ZoneInfo('UTC'))
        
        print(f"Период синхронизации:")
        print(f"  Начало: {earliest_date.strftime('%Y-%m-%d %H:%M:%S')}")
        print(f"  Конец: {end_date.strftime('%Y-%m-%d %H:%M:%S')}")
        print()
        
        # Progress callback
        sync_start_time = time.time()
        last_progress_time = [sync_start_time]
        
        def progress_callback(progress_data):
            try:
                current_time = time.time()
                processed = progress_data.get('processed_leads', 0)
                events = progress_data.get('saved_events', 0)
                
                if current_time - last_progress_time[0] >= 30.0:
                    elapsed = current_time - sync_start_time
                    rate = processed / elapsed if elapsed > 0 else 0
                    timestamp = datetime.now().strftime("%H:%M:%S")
                    print(f"[{timestamp}] Progress: {processed} leads, {events} events | Speed: {rate:.2f} leads/s")
                    last_progress_time[0] = current_time
            except Exception as e:
                print(f"[WARNING] Progress callback error: {e}")
        
        # Run sync
        print("Запуск синхронизации...")
        print()
        
        result = await events_service.sync_events_batch_by_periods(
            start_date=earliest_date,
            end_date=end_date,
            period_days=90,  # Кварталы
            sync_name="historical_period_sync",
            reset_checkpoint=True,
            checkpoint_interval=100,
            progress_callback=progress_callback
        )
        
        # Get final counts
        final_events = db.query(func.count(AmoEvent.id)).scalar()
        final_leads = db.query(func.count(func.distinct(AmoEvent.lead_id))).filter(AmoEvent.lead_id.isnot(None)).scalar()
        
        events_growth = final_events - initial_events
        leads_growth = final_leads - initial_leads
        
        print()
        print("="*80)
        print("РЕЗУЛЬТАТЫ")
        print("="*80)
        print(f"Events: {initial_events:,} → {final_events:,} (+{events_growth:,})")
        print(f"Leads: {initial_leads:,} → {final_leads:,} (+{leads_growth:,})")
        print()
        
        return result
        
    except Exception as e:
        print(f"\n❌ ОШИБКА: {e}")
        import traceback
        traceback.print_exc()
        return None
    finally:
        db.close()
        await amo_service.close()

if __name__ == "__main__":
    result = asyncio.run(sync_historical_period())
    if result:
        print("\n✅ Синхронизация завершена!")
    else:
        print("\n❌ Синхронизация завершилась с ошибкой")

