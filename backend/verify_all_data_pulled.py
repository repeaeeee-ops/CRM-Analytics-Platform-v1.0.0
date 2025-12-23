"""
Comprehensive verification script to check if ALL data is actually pulled from AmoCRM
Compares database content with AmoCRM API to identify missing data
"""
import asyncio
import sys
from datetime import datetime, timedelta
from zoneinfo import ZoneInfo
from sqlalchemy import func, distinct
from sqlalchemy.orm import Session

sys.path.insert(0, 'C:\\Users\\Desctop\\Desktop\\crm-analytics-platform\\backend')

from app.database import SessionLocal
from app.services.amo_auth_service import AmoAuthService
from app.services.amo_service import AmoService
from app.models.amo_event import AmoEvent


async def verify_all_data():
    """Comprehensive verification of all data pulled from AmoCRM"""
    import sys
    import io
    # Fix encoding for Windows console
    if sys.platform == 'win32':
        sys.stdout = io.TextIOWrapper(sys.stdout.buffer, encoding='utf-8', errors='replace')
    
    print("=" * 80)
    print("COMPREHENSIVE DATA VERIFICATION: AmoCRM vs Database")
    print("=" * 80)
    print()
    
    db = SessionLocal()
    try:
        # Initialize services
        print("Connecting to AmoCRM API...")
        auth_service = AmoAuthService()
        amo_service = AmoService(auth_service)
        
        # ========================================
        # 1. VERIFY LEADS
        # ========================================
        print("\n" + "=" * 80)
        print("1. VERIFYING LEADS")
        print("=" * 80)
        
        # Get all leads from AmoCRM
        print("Fetching all leads from AmoCRM...")
        all_amocrm_leads = await amo_service.get_all_leads()
        amocrm_leads_count = len(all_amocrm_leads) if all_amocrm_leads else 0
        print(f"   [OK] AmoCRM: {amocrm_leads_count:,} leads")
        
        # Get unique leads from database
        db_leads_count = db.query(func.count(distinct(AmoEvent.lead_id))).filter(
            AmoEvent.lead_id.isnot(None)
        ).scalar()
        print(f"   [OK] Database: {db_leads_count:,} unique leads")
        
        # Get all lead IDs from database
        db_lead_ids = set(
            row[0] for row in db.query(AmoEvent.lead_id).filter(
                AmoEvent.lead_id.isnot(None)
            ).distinct().all()
        )
        
        # Get all lead IDs from AmoCRM
        amocrm_lead_ids = set(lead.get('id') for lead in all_amocrm_leads if lead.get('id'))
        
        # Find missing leads
        missing_in_db = amocrm_lead_ids - db_lead_ids
        extra_in_db = db_lead_ids - amocrm_lead_ids
        
        print(f"\n   Comparison:")
        print(f"      AmoCRM leads: {len(amocrm_lead_ids):,}")
        print(f"      Database leads: {len(db_lead_ids):,}")
        print(f"      Missing in DB: {len(missing_in_db):,}")
        print(f"      Extra in DB: {len(extra_in_db):,}")
        
        if missing_in_db:
            print(f"\n   [WARNING] Missing leads in database (first 10):")
            for lead_id in list(missing_in_db)[:10]:
                print(f"      - Lead ID: {lead_id}")
        
        if extra_in_db:
            print(f"\n   [WARNING] Extra leads in database (not in AmoCRM, first 10):")
            for lead_id in list(extra_in_db)[:10]:
                print(f"      - Lead ID: {lead_id}")
        
        # ========================================
        # 2. VERIFY EVENTS/NOTES
        # ========================================
        print("\n" + "=" * 80)
        print("2. VERIFYING EVENTS/NOTES")
        print("=" * 80)
        
        # Count events in database
        db_events_count = db.query(func.count(AmoEvent.id)).scalar()
        print(f"   [OK] Database: {db_events_count:,} events")
        
        # Sample check: count notes for a sample of leads
        print("\n   Sampling notes from AmoCRM (checking 50 random leads)...")
        sample_size = min(50, len(all_amocrm_leads))
        sample_leads = all_amocrm_leads[:sample_size] if all_amocrm_leads else []
        
        total_notes_in_sample = 0
        leads_with_notes = 0
        leads_without_notes = 0
        
        for lead in sample_leads:
            lead_id = lead.get('id')
            if not lead_id:
                continue
            
            events_response = await amo_service.get_deal_events(lead_id)
            notes = []
            if events_response and isinstance(events_response, dict):
                embedded = events_response.get('_embedded', {})
                if embedded and isinstance(embedded, dict):
                    notes = embedded.get('notes', [])
                    if not isinstance(notes, list):
                        notes = []
            
            note_count = len(notes) if notes else 0
            total_notes_in_sample += note_count
            
            if note_count > 0:
                leads_with_notes += 1
            else:
                leads_without_notes += 1
        
        avg_notes_per_lead = total_notes_in_sample / sample_size if sample_size > 0 else 0
        estimated_total_notes = int(avg_notes_per_lead * amocrm_leads_count)
        
        print(f"   Sample results:")
        print(f"      Sample size: {sample_size} leads")
        print(f"      Total notes in sample: {total_notes_in_sample}")
        print(f"      Average notes per lead: {avg_notes_per_lead:.2f}")
        print(f"      Leads with notes: {leads_with_notes}")
        print(f"      Leads without notes: {leads_without_notes}")
        print(f"      Estimated total notes in AmoCRM: ~{estimated_total_notes:,}")
        
        # Check events by type in database
        events_by_type = db.query(
            AmoEvent.event_type,
            func.count(AmoEvent.id).label('count')
        ).group_by(AmoEvent.event_type).all()
        
        print(f"\n   Events by type in database:")
        for event_type, count in events_by_type:
            print(f"      {event_type or 'None'}: {count:,}")
        
        # ========================================
        # 3. VERIFY DATE RANGE COVERAGE
        # ========================================
        print("\n" + "=" * 80)
        print("3. VERIFYING DATE RANGE COVERAGE")
        print("=" * 80)
        
        # Get date range from database
        earliest_db = db.query(func.min(AmoEvent.date_created)).scalar()
        latest_db = db.query(func.max(AmoEvent.date_created)).scalar()
        
        print(f"   [OK] Database date range:")
        if earliest_db:
            print(f"      Earliest: {earliest_db.strftime('%Y-%m-%d %H:%M:%S')} UTC")
        if latest_db:
            print(f"      Latest: {latest_db.strftime('%Y-%m-%d %H:%M:%S')} UTC")
        
        # Get date range from AmoCRM (sample)
        print(f"\n   Checking date range in AmoCRM (sampling {sample_size} leads)...")
        earliest_amocrm = None
        latest_amocrm = None
        
        for lead in sample_leads:
            lead_id = lead.get('id')
            if not lead_id:
                continue
            
            # Check lead created_at
            lead_created = lead.get('created_at')
            if lead_created:
                lead_date = datetime.fromtimestamp(lead_created, tz=ZoneInfo('UTC'))
                if earliest_amocrm is None or lead_date < earliest_amocrm:
                    earliest_amocrm = lead_date
                if latest_amocrm is None or lead_date > latest_amocrm:
                    latest_amocrm = lead_date
            
            # Check notes dates
            events_response = await amo_service.get_deal_events(lead_id)
            if events_response and isinstance(events_response, dict):
                embedded = events_response.get('_embedded', {})
                if embedded and isinstance(embedded, dict):
                    notes = embedded.get('notes', [])
                    if notes:
                        for note in notes:
                            note_created = note.get('created_at')
                            if note_created:
                                note_date = datetime.fromtimestamp(note_created, tz=ZoneInfo('UTC'))
                                if earliest_amocrm is None or note_date < earliest_amocrm:
                                    earliest_amocrm = note_date
                                if latest_amocrm is None or note_date > latest_amocrm:
                                    latest_amocrm = note_date
        
        if earliest_amocrm:
            print(f"   [OK] AmoCRM sample date range:")
            print(f"      Earliest: {earliest_amocrm.strftime('%Y-%m-%d %H:%M:%S')} UTC")
            if latest_amocrm:
                print(f"      Latest: {latest_amocrm.strftime('%Y-%m-%d %H:%M:%S')} UTC")
        
        # Check for gaps
        if earliest_db and earliest_amocrm:
            # Make both timezone-aware for comparison
            if earliest_db.tzinfo is None:
                earliest_db = earliest_db.replace(tzinfo=ZoneInfo('UTC'))
            if earliest_amocrm.tzinfo is None:
                earliest_amocrm = earliest_amocrm.replace(tzinfo=ZoneInfo('UTC'))
            
            if earliest_amocrm < earliest_db:
                gap_days = (earliest_db - earliest_amocrm).days
                print(f"\n   [WARNING] GAP DETECTED: Missing {gap_days} days of historical data")
                print(f"      AmoCRM earliest: {earliest_amocrm.strftime('%Y-%m-%d')}")
                print(f"      Database earliest: {earliest_db.strftime('%Y-%m-%d')}")
        
        # ========================================
        # 4. VERIFY CONTACTS
        # ========================================
        print("\n" + "=" * 80)
        print("4. VERIFYING CONTACTS")
        print("=" * 80)
        
        # Count events with contacts in database
        db_events_with_contacts = db.query(func.count(AmoEvent.id)).filter(
            AmoEvent.contacts_id.isnot(None)
        ).scalar()
        
        db_events_with_phones = db.query(func.count(AmoEvent.id)).filter(
            AmoEvent.contacts_phones.isnot(None)
        ).scalar()
        
        print(f"   [OK] Database:")
        print(f"      Events with contact ID: {db_events_with_contacts:,}")
        print(f"      Events with phone numbers: {db_events_with_phones:,}")
        
        # Sample check contacts in AmoCRM
        print(f"\n   Sampling contacts from AmoCRM (checking {sample_size} leads)...")
        leads_with_contacts = 0
        leads_with_phones = 0
        
        for lead in sample_leads:
            lead_id = lead.get('id')
            if not lead_id:
                continue
            
            # Get lead details with contacts
            lead_details = await amo_service.get_lead_details(lead_id)
            if lead_details and isinstance(lead_details, dict):
                embedded = lead_details.get('_embedded', {})
                if embedded and isinstance(embedded, dict):
                    contacts = embedded.get('contacts', [])
                    if contacts:
                        leads_with_contacts += 1
                        # Check for phones
                        for contact in contacts:
                            if isinstance(contact, dict):
                                custom_fields = contact.get('custom_fields_values', [])
                                if custom_fields:
                                    for field in custom_fields:
                                        if field.get('field_code') == 'PHONE':
                                            leads_with_phones += 1
                                            break
        
        print(f"   Sample results:")
        print(f"      Leads with contacts: {leads_with_contacts}/{sample_size}")
        print(f"      Leads with phones: {leads_with_phones}/{sample_size}")
        
        # ========================================
        # 5. VERIFY CUSTOM FIELDS
        # ========================================
        print("\n" + "=" * 80)
        print("5. VERIFYING CUSTOM FIELDS")
        print("=" * 80)
        
        # Check if key custom fields are populated
        key_fields = [
            ('lead_source', 'lead_lead_source'),
            ('customer_category', 'lead_customer_category'),
            ('request_location', 'lead_request_location'),
            ('utm_source', 'lead_utm_source'),
        ]
        
        print(f"   Checking key custom fields in database:")
        for field_key, db_field in key_fields:
            count = db.query(func.count(AmoEvent.id)).filter(
                getattr(AmoEvent, db_field).isnot(None)
            ).scalar()
            total = db_events_count
            percentage = (count / total * 100) if total > 0 else 0
            print(f"      {db_field}: {count:,} ({percentage:.1f}%)")
        
        # ========================================
        # 6. SUMMARY REPORT
        # ========================================
        print("\n" + "=" * 80)
        print("SUMMARY REPORT")
        print("=" * 80)
        
        print(f"\n[OK] DATA COMPLETENESS:")
        print(f"   Leads: {db_leads_count:,} / {amocrm_leads_count:,} ({db_leads_count/amocrm_leads_count*100:.1f}%)" if amocrm_leads_count > 0 else f"   Leads: {db_leads_count:,} / {amocrm_leads_count:,}")
        print(f"   Events: {db_events_count:,} (estimated ~{estimated_total_notes:,} notes in AmoCRM)")
        print(f"   Missing leads: {len(missing_in_db):,}")
        print(f"   Extra leads: {len(extra_in_db):,}")
        
        if missing_in_db:
            print(f"\n[WARNING] ISSUES FOUND:")
            print(f"   - {len(missing_in_db):,} leads from AmoCRM are missing in database")
            print(f"   - Recommendation: Run full sync to pull missing leads")
        
        if earliest_db and earliest_amocrm:
            # Make both timezone-aware for comparison
            if earliest_db.tzinfo is None:
                earliest_db = earliest_db.replace(tzinfo=ZoneInfo('UTC'))
            if earliest_amocrm.tzinfo is None:
                earliest_amocrm = earliest_amocrm.replace(tzinfo=ZoneInfo('UTC'))
            
            if earliest_amocrm < earliest_db:
                gap_days = (earliest_db - earliest_amocrm).days
                print(f"\n[WARNING] DATE GAP DETECTED:")
                print(f"   - Missing {gap_days} days of historical data")
                print(f"   - Recommendation: Run historical sync for period {earliest_amocrm.strftime('%Y-%m-%d')} to {earliest_db.strftime('%Y-%m-%d')}")
        
        print(f"\n[OK] VERIFICATION COMPLETE")
        print("=" * 80)
        
        return {
            'amocrm_leads': amocrm_leads_count,
            'db_leads': db_leads_count,
            'db_events': db_events_count,
            'estimated_notes': estimated_total_notes,
            'missing_leads': len(missing_in_db),
            'extra_leads': len(extra_in_db),
            'earliest_db': earliest_db.isoformat() if earliest_db else None,
            'latest_db': latest_db.isoformat() if latest_db else None,
            'earliest_amocrm': earliest_amocrm.isoformat() if earliest_amocrm else None,
        }
        
    except Exception as e:
        print(f"\n[ERROR] ERROR: {e}")
        import traceback
        traceback.print_exc()
        return None
    finally:
        db.close()
        await amo_service.close()


if __name__ == "__main__":
    result = asyncio.run(verify_all_data())
    if result:
        print(f"\n[OK] Verification completed successfully")
    else:
        print(f"\n[ERROR] Verification failed")
        sys.exit(1)

