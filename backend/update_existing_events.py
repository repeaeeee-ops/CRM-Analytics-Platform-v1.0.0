"""
Script to update all existing events with correct user names, pipelines, and statuses
This forces a refresh of reference data for all existing records
"""
import asyncio
import sys
from datetime import datetime, timedelta
from sqlalchemy.orm import Session

from app.database import SessionLocal
from app.services.amo_service import AmoService, AmoAuthService
from app.services.amo_events_service import AmoEventsService
from app.models.amo_event import AmoEvent


async def update_all_events():
    """Update all existing events with fresh reference data"""
    db: Session = SessionLocal()
    
    try:
        print("🔄 Starting update of all existing events...")
        
        # Initialize services
        auth_service = AmoAuthService()
        amo_service = AmoService(auth_service)
        events_service = AmoEventsService(db, amo_service)
        
        # Load reference dictionaries
        print("📚 Loading reference dictionaries from AmoCRM...")
        await events_service.load_reference_dictionaries()
        
        print(f"✅ Loaded {len(events_service.users_cache)} users")
        print(f"✅ Loaded {len(events_service.pipelines_cache)} pipelines")
        print(f"✅ Loaded {len(events_service.statuses_cache)} statuses")
        
        # Get all events
        all_events = db.query(AmoEvent).all()
        print(f"📦 Found {len(all_events)} events to update")
        
        updated_count = 0
        
        for event in all_events:
            try:
                # Get lead data from AmoCRM
                lead_data = await amo_service.get_lead_details(event.lead_id)
                
                if not lead_data:
                    print(f"⚠️  Lead {event.lead_id} not found in AmoCRM, skipping...")
                    continue
                
                # Get event data (we'll use the lead's updated_at as event timestamp)
                event_data = {
                    'id': event.id,
                    'created_at': event.event_created_at or lead_data.get('updated_at'),
                    'note_type': event.event_type or 'lead_updated',
                    'created_by': event.event_created_by_id,
                }
                
                # Transform with fresh reference data
                event_dto = await events_service.transform_amo_data_to_event(lead_data, event_data)
                
                # Update the event
                for key, value in event_dto.items():
                    if hasattr(event, key) and key != 'raw':
                        setattr(event, key, value)
                
                updated_count += 1
                
                if updated_count % 10 == 0:
                    db.commit()
                    print(f"  ✅ Updated {updated_count}/{len(all_events)} events...")
                
            except Exception as e:
                print(f"❌ Error updating event {event.id}: {e}")
                continue
        
        # Final commit
        db.commit()
        print(f"\n✅ Successfully updated {updated_count} events!")
        
    except Exception as e:
        print(f"❌ Error: {e}")
        db.rollback()
        raise
    finally:
        db.close()


if __name__ == "__main__":
    asyncio.run(update_all_events())

