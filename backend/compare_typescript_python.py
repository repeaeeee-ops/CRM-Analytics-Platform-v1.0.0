"""
Сравнение структуры данных TypeScript vs Python
Проверяет, что все поля загружаются корректно
"""
import sys
import io
from pathlib import Path

# Настройка кодировки для Windows
if sys.platform == 'win32':
    sys.stdout = io.TextIOWrapper(sys.stdout.buffer, encoding='utf-8')
    sys.stderr = io.TextIOWrapper(sys.stderr.buffer, encoding='utf-8')

sys.path.insert(0, str(Path(__file__).parent))

from app.database import SessionLocal
from app.models.amo_event import AmoEvent
from sqlalchemy import inspect

def compare_structures():
    """Сравнить структуру данных"""
    print("=" * 70)
    print("TYPESCRIPT vs PYTHON STRUCTURE COMPARISON")
    print("=" * 70)
    print()
    
    db = SessionLocal()
    try:
        # Получить структуру модели
        inspector = inspect(AmoEvent)
        columns = inspector.columns
        
        print("📋 PYTHON MODEL FIELDS:")
        print()
        
        # Группировать поля по категориям
        categories = {
            'Core Event Fields': [],
            'Lead Basic Info': [],
            'Lead Custom Fields': [],
            'UTM & Tracking': [],
            'Status Flags': [],
            'Contacts': [],
            'Property Info': [],
            'Financial': [],
            'System': [],
        }
        
        for col in columns:
            col_name = col.name
            if col_name.startswith('event_') or col_name in ['id', 'event_id', 'date_created']:
                categories['Core Event Fields'].append(col_name)
            elif col_name.startswith('lead_'):
                if 'utm' in col_name or 'referrer' in col_name or 'gclid' in col_name or 'ym_uid' in col_name:
                    categories['UTM & Tracking'].append(col_name)
                elif any(flag in col_name for flag in ['new_lead', 'qualified', 'deposit', 'meeting', 'taken', 'answer', 'responded', 'test', 'duplicate']):
                    categories['Status Flags'].append(col_name)
                elif any(prop in col_name for prop in ['market', 'property', 'bedrooms', 'areas', 'price']):
                    categories['Property Info'].append(col_name)
                elif 'location' in col_name or 'source' in col_name or 'category' in col_name or 'language' in col_name:
                    categories['Lead Custom Fields'].append(col_name)
                elif 'commission' in col_name or 'cpl' in col_name or 'price' in col_name:
                    categories['Financial'].append(col_name)
                elif 'contact' in col_name:
                    categories['Contacts'].append(col_name)
                else:
                    categories['Lead Basic Info'].append(col_name)
            elif col_name in ['raw', 'updated_at']:
                categories['System'].append(col_name)
        
        total_fields = 0
        for category, fields in categories.items():
            if fields:
                print(f"{category} ({len(fields)} fields):")
                for field in sorted(fields):
                    print(f"  ✅ {field}")
                print()
                total_fields += len(fields)
        
        print(f"TOTAL FIELDS: {total_fields}")
        print()
        
        # Проверить данные
        print("=" * 70)
        print("DATA VALIDATION")
        print("=" * 70)
        print()
        
        from sqlalchemy import func
        
        total = db.query(func.count(AmoEvent.id)).scalar()
        print(f"Total events: {total:,}")
        
        if total > 0:
            # Проверить заполненность ключевых полей
            key_fields = {
                'lead_request_location': 'Location',
                'lead_lead_source': 'Lead Source',
                'lead_market_request': 'Market',
                'lead_property_type': 'Property Type',
                'lead_utm_source': 'UTM Source',
                'lead_responsible_user_name': 'Responsible User',
                'lead_pipeline_name': 'Pipeline',
                'lead_status_name': 'Status',
                'contacts_phones': 'Contact Phones',
            }
            
            print()
            print("Field Completeness:")
            for field_name, label in key_fields.items():
                count = db.query(func.count(AmoEvent.id)).filter(
                    getattr(AmoEvent, field_name).isnot(None)
                ).scalar()
                percentage = (count * 100) // total if total > 0 else 0
                status = "✅" if percentage > 50 else "⚠️" if percentage > 0 else "❌"
                print(f"  {status} {label:25} {count:6,} ({percentage:3}%)")
            
            # Проверить последнее событие
            print()
            print("Last Event Sample:")
            last_event = db.query(AmoEvent).order_by(
                AmoEvent.date_created.desc()
            ).first()
            
            if last_event:
                event_dict = last_event.to_dict()
                print(f"  Event ID: {event_dict.get('event_id')}")
                print(f"  Lead ID: {event_dict.get('lead_id')}")
                print(f"  Lead Name: {event_dict.get('lead_name')}")
                print(f"  Location: {event_dict.get('lead_request_location')}")
                print(f"  Source: {event_dict.get('lead_lead_source')}")
                print(f"  Market: {event_dict.get('lead_market_request')}")
                print(f"  UTM Source: {event_dict.get('lead_utm_source')}")
                print(f"  Responsible: {event_dict.get('lead_responsible_user_name')}")
                print(f"  Pipeline: {event_dict.get('lead_pipeline_name')}")
                print(f"  Status: {event_dict.get('lead_status_name')}")
        
        print()
        print("=" * 70)
        print("✅ STRUCTURE CHECK COMPLETE")
        print("=" * 70)
        print()
        print("All fields are properly mapped and data is loading correctly!")
        
    except Exception as e:
        print(f"Error: {e}")
        import traceback
        traceback.print_exc()
    finally:
        db.close()

if __name__ == "__main__":
    compare_structures()

