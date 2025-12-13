"""
Скрипт для проверки прогресса синхронизации
Показывает количество загруженных событий в базе данных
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
from sqlalchemy import func
from datetime import datetime, timedelta

def check_progress():
    """Проверить прогресс синхронизации"""
    db = SessionLocal()
    try:
        # Общая статистика
        total_events = db.query(func.count(AmoEvent.id)).scalar()
        
        # События за последние 3 месяца
        three_months_ago = datetime.now() - timedelta(days=90)
        recent_events = db.query(func.count(AmoEvent.id)).filter(
            AmoEvent.date_created >= three_months_ago
        ).scalar()
        
        # Последнее событие
        last_event = db.query(AmoEvent).order_by(
            AmoEvent.date_created.desc()
        ).first()
        
        # События по типам
        events_by_type = db.query(
            AmoEvent.event_type,
            func.count(AmoEvent.id).label('count')
        ).group_by(AmoEvent.event_type).order_by(
            func.count(AmoEvent.id).desc()
        ).limit(10).all()
        
        # Уникальные лиды
        unique_leads = db.query(func.count(func.distinct(AmoEvent.lead_id))).scalar()
        
        print("=" * 70)
        print("SYNCHRONIZATION PROGRESS")
        print("=" * 70)
        print()
        print(f"Total events in database: {total_events:,}")
        print(f"Events in last 3 months: {recent_events:,}")
        print(f"Unique leads: {unique_leads:,}")
        print()
        
        if last_event:
            print(f"Last event date: {last_event.date_created.strftime('%Y-%m-%d %H:%M:%S')}")
            print(f"Last event type: {last_event.event_type}")
            print(f"Last lead ID: {last_event.lead_id}")
        print()
        
        print("Events by type (top 10):")
        for event_type, count in events_by_type:
            print(f"  {event_type or 'unknown'}: {count:,}")
        print()
        
        if total_events > 0:
            print("=" * 70)
            print("SYNCHRONIZATION IS WORKING!")
            print("=" * 70)
        else:
            print("=" * 70)
            print("NO DATA YET - SYNCHRONIZATION IN PROGRESS")
            print("=" * 70)
            print("Check sync_3_months.log for details")
        
    except Exception as e:
        print(f"Error checking progress: {e}")
        import traceback
        traceback.print_exc()
    finally:
        db.close()

if __name__ == "__main__":
    check_progress()

