"""
Мониторинг загрузки данных в реальном времени
Показывает процесс синхронизации и проверяет структуру данных
"""
import asyncio
import sys
import io
import time
from pathlib import Path
from datetime import datetime
from sqlalchemy import func

# Настройка кодировки для Windows
if sys.platform == 'win32':
    sys.stdout = io.TextIOWrapper(sys.stdout.buffer, encoding='utf-8')
    sys.stderr = io.TextIOWrapper(sys.stderr.buffer, encoding='utf-8')

sys.path.insert(0, str(Path(__file__).parent))

from app.database import SessionLocal
from app.models.amo_event import AmoEvent

def check_data_structure():
    """Проверить структуру данных и сравнить с ожидаемой"""
    db = SessionLocal()
    try:
        # Получить последние 5 событий для проверки структуры
        recent_events = db.query(AmoEvent).order_by(
            AmoEvent.date_created.desc()
        ).limit(5).all()
        
        if not recent_events:
            print("⚠️  No events in database yet")
            return
        
        print("=" * 70)
        print("DATA STRUCTURE CHECK")
        print("=" * 70)
        print()
        
        # Проверить структуру первого события
        event = recent_events[0]
        event_dict = event.to_dict()
        
        print("📋 CHECKING REQUIRED FIELDS:")
        print()
        
        # Основные поля
        required_fields = {
            'event_id': 'Event ID',
            'lead_id': 'Lead ID',
            'lead_name': 'Lead Name',
            'date_created': 'Date Created',
            'event_type': 'Event Type',
            'lead_request_location': 'Location',
            'lead_lead_source': 'Lead Source',
            'lead_market_request': 'Market',
            'lead_property_type': 'Property Type',
            'lead_utm_source': 'UTM Source',
            'lead_utm_medium': 'UTM Medium',
            'lead_utm_campaign': 'UTM Campaign',
            'lead_responsible_user_name': 'Responsible User',
            'lead_pipeline_name': 'Pipeline',
            'lead_status_name': 'Status',
            'contacts_phones': 'Contact Phones',
        }
        
        missing_fields = []
        present_fields = []
        
        for field, label in required_fields.items():
            value = event_dict.get(field)
            if value is not None and value != '':
                present_fields.append(f"  ✅ {label}: {str(value)[:50]}")
            else:
                missing_fields.append(f"  ❌ {label}: MISSING")
        
        print("PRESENT FIELDS:")
        for field in present_fields:
            print(field)
        print()
        
        if missing_fields:
            print("MISSING FIELDS:")
            for field in missing_fields:
                print(field)
            print()
        
        # Статистика заполненности
        print("=" * 70)
        print("DATA COMPLETENESS STATISTICS")
        print("=" * 70)
        print()
        
        total = db.query(func.count(AmoEvent.id)).scalar()
        
        checks = {
            'Total Events': db.query(func.count(AmoEvent.id)).scalar(),
            'With Location': db.query(func.count(AmoEvent.id)).filter(
                AmoEvent.lead_request_location.isnot(None)
            ).scalar(),
            'With Source': db.query(func.count(AmoEvent.id)).filter(
                AmoEvent.lead_lead_source.isnot(None)
            ).scalar(),
            'With Market': db.query(func.count(AmoEvent.id)).filter(
                AmoEvent.lead_market_request.isnot(None)
            ).scalar(),
            'With UTM Source': db.query(func.count(AmoEvent.id)).filter(
                AmoEvent.lead_utm_source.isnot(None)
            ).scalar(),
            'With Responsible User': db.query(func.count(AmoEvent.id)).filter(
                AmoEvent.lead_responsible_user_name.isnot(None)
            ).scalar(),
            'With Pipeline': db.query(func.count(AmoEvent.id)).filter(
                AmoEvent.lead_pipeline_name.isnot(None)
            ).scalar(),
            'With Status': db.query(func.count(AmoEvent.id)).filter(
                AmoEvent.lead_status_name.isnot(None)
            ).scalar(),
            'With Contact Phones': db.query(func.count(AmoEvent.id)).filter(
                AmoEvent.contacts_phones.isnot(None)
            ).scalar(),
        }
        
        for label, count in checks.items():
            if total > 0:
                percentage = (count * 100) // total
                print(f"  {label:30} {count:6,} ({percentage:3}%)")
            else:
                print(f"  {label:30} {count:6,}")
        
        print()
        
        # Проверить структуру JSON
        print("=" * 70)
        print("SAMPLE EVENT STRUCTURE")
        print("=" * 70)
        print()
        print("First event fields:")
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
        
        # Проверить все доступные поля
        all_fields = list(event_dict.keys())
        print(f"Total fields in event: {len(all_fields)}")
        print()
        
    except Exception as e:
        print(f"Error checking structure: {e}")
        import traceback
        traceback.print_exc()
    finally:
        db.close()

def monitor_live():
    """Мониторинг загрузки в реальном времени"""
    print("=" * 70)
    print("LIVE SYNC MONITORING")
    print("=" * 70)
    print()
    print("Monitoring data loading in real-time...")
    print("Press Ctrl+C to stop")
    print()
    
    db = SessionLocal()
    try:
        last_count = 0
        iteration = 0
        
        while True:
            iteration += 1
            current_time = datetime.now().strftime("%H:%M:%S")
            
            # Получить текущую статистику
            total = db.query(func.count(AmoEvent.id)).scalar()
            recent = db.query(func.count(AmoEvent.id)).filter(
                AmoEvent.date_created >= datetime.now().replace(hour=0, minute=0, second=0, microsecond=0)
            ).scalar()
            
            # Последнее событие
            last_event = db.query(AmoEvent).order_by(
                AmoEvent.date_created.desc()
            ).first()
            
            # Изменение за последнюю итерацию
            new_events = total - last_count
            last_count = total
            
            # Вывести статистику
            print(f"[{current_time}] Iteration {iteration}")
            print(f"  Total events: {total:,}")
            if new_events > 0:
                print(f"  New events: +{new_events:,}")
            print(f"  Today: {recent:,}")
            
            if last_event:
                print(f"  Last event: Lead {last_event.lead_id} at {last_event.date_created.strftime('%H:%M:%S')}")
                print(f"  Last event type: {last_event.event_type}")
                if last_event.lead_name:
                    print(f"  Last lead name: {last_event.lead_name[:50]}")
            
            # Проверить структуру каждые 10 итераций
            if iteration % 10 == 0:
                print()
                print("  Checking data structure...")
                with_location = db.query(func.count(AmoEvent.id)).filter(
                    AmoEvent.lead_request_location.isnot(None)
                ).scalar()
                with_source = db.query(func.count(AmoEvent.id)).filter(
                    AmoEvent.lead_lead_source.isnot(None)
                ).scalar()
                print(f"  Events with location: {with_location:,} ({with_location*100//total if total > 0 else 0}%)")
                print(f"  Events with source: {with_source:,} ({with_source*100//total if total > 0 else 0}%)")
            
            print()
            
            # Ждать 5 секунд перед следующей проверкой
            time.sleep(5)
            
    except KeyboardInterrupt:
        print()
        print("Monitoring stopped by user")
    except Exception as e:
        print(f"Error: {e}")
        import traceback
        traceback.print_exc()
    finally:
        db.close()

if __name__ == "__main__":
    import argparse
    
    parser = argparse.ArgumentParser(description='Monitor data loading')
    parser.add_argument('--live', action='store_true', help='Live monitoring mode')
    parser.add_argument('--check', action='store_true', help='Check data structure')
    
    args = parser.parse_args()
    
    if args.live:
        monitor_live()
    elif args.check:
        check_data_structure()
    else:
        # По умолчанию - проверка структуры
        check_data_structure()
        print()
        print("=" * 70)
        print("For live monitoring, run: python monitor_sync_live.py --live")
        print("=" * 70)

