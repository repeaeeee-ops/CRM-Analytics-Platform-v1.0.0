#!/usr/bin/env python3
"""
Field Mapping Diagnostic Script
Checks actual data from AmoCRM API to verify field mappings
"""
import asyncio
import json
import sys
import os
from pathlib import Path

# Add backend to path
sys.path.insert(0, str(Path(__file__).parent.parent / 'backend'))

from app.services.amo_service import AmoService
from app.services.amo_events_service import AmoEventsService
from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker
from dotenv import load_dotenv

# Load environment
load_dotenv(Path(__file__).parent.parent / 'backend' / '.env')

async def main():
    """Check field mappings for a few sample leads"""
    
    print("=" * 80)
    print("FIELD MAPPING DIAGNOSTIC")
    print("=" * 80)
    print()
    
    # Create database session
    database_url = os.getenv('DATABASE_URL')
    if not database_url:
        print("❌ ERROR: DATABASE_URL not found in .env")
        return
    
    engine = create_engine(database_url)
    SessionLocal = sessionmaker(bind=engine)
    db = SessionLocal()
    
    try:
        # Initialize services
        amo_service = AmoService()
        events_service = AmoEventsService(db, amo_service)
        
        # Load reference data
        print("📚 Loading reference dictionaries...")
        await events_service.load_reference_dictionaries()
        print()
        
        # Get last 5 leads
        print("📥 Fetching last 5 leads from AmoCRM...")
        leads_response = await amo_service.get_last_200_leads()
        
        if not leads_response or '_embedded' not in leads_response:
            print("❌ ERROR: Could not fetch leads from AmoCRM")
            return
        
        leads = leads_response['_embedded']['leads'][:5]
        print(f"✅ Got {len(leads)} leads")
        print()
        
        # Check each lead
        for i, lead in enumerate(leads, 1):
            lead_id = lead.get('id')
            print(f"\n{'=' * 80}")
            print(f"LEAD #{i}: ID = {lead_id}")
            print(f"{'=' * 80}")
            
            # Get lead name (direct field)
            lead_name = lead.get('name')
            print(f"\n📌 lead_name (from lead.name):")
            print(f"   Value: '{lead_name}'")
            print(f"   Type: {type(lead_name).__name__}")
            
            # Get market (custom field)
            market_value = events_service.get_custom_field_value(lead, 'market')
            print(f"\n📌 lead_market_request (from custom field 'market', ID 722819):")
            print(f"   Value: '{market_value}'")
            print(f"   Type: {type(market_value).__name__ if market_value else 'None'}")
            
            # Get property_type (custom field)
            property_type_value = events_service.get_custom_field_value(lead, 'property_type')
            print(f"\n📌 lead_property_type (from custom field 'property_type', ID 726475):")
            print(f"   Value: '{property_type_value}'")
            print(f"   Type: {type(property_type_value).__name__ if property_type_value else 'None'}")
            
            # Check if values look swapped
            print(f"\n🔍 ANALYSIS:")
            if market_value and len(str(market_value)) > 50:
                print(f"   ⚠️  WARNING: 'market' value is very long ({len(str(market_value))} chars)")
                print(f"   ⚠️  This might actually be a deal name, not a market type!")
            
            if lead_name and len(str(lead_name)) < 20:
                print(f"   ⚠️  WARNING: 'lead_name' is very short ({len(str(lead_name))} chars)")
                print(f"   ⚠️  This might be a market type, not a deal name!")
            
            # Show all custom fields for debugging
            print(f"\n📋 ALL CUSTOM FIELDS:")
            custom_fields = lead.get('custom_fields_values', [])
            if custom_fields:
                for field in custom_fields[:10]:  # Show first 10
                    field_id = field.get('field_id')
                    field_name = field.get('field_name', 'Unknown')
                    values = field.get('values', [])
                    if values and len(values) > 0:
                        value = values[0].get('value')
                        print(f"   - ID {field_id} ({field_name}): '{value}'")
            else:
                print("   (No custom fields found)")
        
        print(f"\n{'=' * 80}")
        print("SUMMARY")
        print(f"{'=' * 80}")
        print("\nPlease compare these values with:")
        print("1. What you see in the dashboard at http://localhost:3000/all-data")
        print("2. What you see in Google Sheets reference table")
        print("3. What you see in AmoCRM web interface")
        print()
        print("If the values don't match expectations, the custom field IDs might be wrong.")
        print()
        
    finally:
        db.close()

if __name__ == '__main__':
    asyncio.run(main())
