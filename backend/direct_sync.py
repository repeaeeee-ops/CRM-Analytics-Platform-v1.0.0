"""
Direct sync execution without API - runs sync directly
"""
import sys
import os
from pathlib import Path

# Add backend to path
backend_path = Path(__file__).parent
sys.path.insert(0, str(backend_path))

from datetime import datetime
from sqlalchemy.orm import Session
from app.database import get_db, init_db
from app.services.amo_auth_service import AmoAuthService
from app.services.amo_service import AmoService
from app.services.amo_events_service import AmoEventsService
from app.services.sync_utils import RateLimiter

def run_direct_sync():
    """Run sync directly without API"""
    print("="*80)
    print("DIRECT SYNCHRONIZATION")
    print("="*80)
    print(f"Period: 2025-06-01 to 2025-12-15")
    print(f"Reset: true")
    print()
    
    # Initialize database
    print("Initializing database...")
    init_db()
    
    # Get database session
    db = next(get_db())
    
    try:
        # Create services with all optimizations
        print("Creating services with optimizations...")
        print("  - Rate Limiter: 50 RPS")
        print("  - Concurrency: 25 parallel requests")
        print("  - Batch size: 5000 operations")
        print("  - Queue writer: enabled")
        print("  - Caching: enabled")
        print("  - Smart retry: enabled")
        print("  - Checkpoint: enabled")
        print()
        
        auth_service = AmoAuthService()
        rate_limiter = RateLimiter(rps=50.0)
        amo_service = AmoService(auth_service, rate_limiter=rate_limiter, concurrency=25)
        events_service = AmoEventsService(db, amo_service, batch_size=5000, use_queue_writer=True)
        
        # FULL SYNC: Load ALL leads without any date filtering
        # This ensures we get all available data from AmoCRM API
        print("FULL SYNC MODE: Loading ALL leads without date filters")
        print("   This will fetch all leads available through our API account")
        
        # Enhanced progress callback with all metrics
        def progress_callback(progress_data):
            timestamp = datetime.now().strftime("%H:%M:%S")
            processed = progress_data.get('processed_leads', 0)
            events = progress_data.get('saved_events', 0)
            errors = progress_data.get('errors', 0)
            
            # Get additional metrics from services
            rate_limiter_stats = amo_service.rate_limiter.get_stats()
            actual_rps = rate_limiter_stats.get('actual_rps', 0)
            inflight = rate_limiter_stats.get('inflight_requests', 0)
            
            print(f"[{timestamp}] Progress: {processed} leads, {events} events, {errors} errors")
            print(f"         API: {actual_rps:.1f}/50.0 RPS, Inflight: {inflight}")
            if progress_data.get('last_checkpoint'):
                print(f"         Checkpoint: {progress_data['last_checkpoint']}")
        
        # Run sync
        print("\nStarting synchronization...")
        print("-"*80)
        
        # For full sync, we still need dates for checkpoint tracking, but they won't be used for filtering
        # Use wide range to ensure checkpoint works correctly
        from datetime import timedelta
        start_date = (datetime.now() - timedelta(days=365)).replace(hour=0, minute=0, second=0)
        end_date = (datetime.now() + timedelta(days=30)).replace(hour=23, minute=59, second=59)
        
        import asyncio
        result = asyncio.run(
            events_service.sync_events_for_period(
                start_date=start_date,
                end_date=end_date,
                sync_name="amo_events_full_sync",
                reset_checkpoint=True,
                checkpoint_interval=100,
                progress_callback=progress_callback,
                full_sync=True  # Enable full sync mode - no date filtering
            )
        )
        
        print("\n" + "="*80)
        print("SYNCHRONIZATION COMPLETED")
        print("="*80)
        print(f"Total Events: {result.get('total', 0)}")
        print(f"New Events: {result.get('new', 0)}")
        print(f"Updated Events: {result.get('updated', 0)}")
        print(f"Errors: {result.get('errors', 0)}")
        print()
        
        # Final DB counts
        from app.models.amo_event import AmoEvent
        from sqlalchemy import func
        db_events_count = db.query(func.count(AmoEvent.id)).scalar()
        db_leads_count = db.query(func.count(func.distinct(AmoEvent.lead_id))).filter(AmoEvent.lead_id.isnot(None)).scalar()
        print(f"Final DB Counts:")
        print(f"  Total Events: {db_events_count}")
        print(f"  Unique Leads: {db_leads_count}")
        
    except Exception as e:
        print(f"\nERROR: {e}")
        import traceback
        traceback.print_exc()
    finally:
        db.close()

if __name__ == "__main__":
    run_direct_sync()

