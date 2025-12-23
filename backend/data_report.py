"""
Детальный отчёт по объёму данных в платформе
Показывает статистику из базы данных для сравнения с AmoCRM
"""
import sys
from pathlib import Path

# Fix Windows console encoding
if sys.platform == 'win32':
    import io
    sys.stdout = io.TextIOWrapper(sys.stdout.buffer, encoding='utf-8', errors='replace')
    sys.stderr = io.TextIOWrapper(sys.stderr.buffer, encoding='utf-8', errors='replace')

backend_path = Path(__file__).parent
sys.path.insert(0, str(backend_path))

from app.database import SessionLocal, init_db
from sqlalchemy import text, func
from app.models.amo_event import AmoEvent
from datetime import datetime


def generate_data_report():
    """Генерация детального отчёта по данным"""
    print("=" * 80)
    print("ОТЧЁТ ПО ОБЪЁМУ ДАННЫХ В ПЛАТФОРМЕ")
    print("=" * 80)
    print()
    
    db = SessionLocal()
    try:
        init_db()
        
        # 1. Общая статистика
        print("📊 ОБЩАЯ СТАТИСТИКА")
        print("-" * 80)
        
        total_events = db.query(func.count(AmoEvent.id)).scalar()
        total_leads = db.query(func.count(func.distinct(AmoEvent.lead_id))).filter(
            AmoEvent.lead_id.isnot(None)
        ).scalar()
        
        print(f"Всего событий (Events): {total_events:,}")
        print(f"Уникальных лидов (Leads): {total_leads:,}")
        print()
        
        # 2. Диапазон дат
        print("📅 ДИАПАЗОН ДАТ")
        print("-" * 80)
        
        result = db.execute(text("""
            SELECT 
                MIN(date_created) as min_date,
                MAX(date_created) as max_date,
                MIN(lead_created_at) as min_lead_created,
                MAX(lead_created_at) as max_lead_created
            FROM amo_events
        """))
        row = result.fetchone()
        
        min_date = row[0] if row and row[0] else None
        max_date = row[1] if row and row[1] else None
        min_lead_ts = row[2] if row and row[2] else None
        max_lead_ts = row[3] if row and row[3] else None
        
        if min_date and max_date:
            print(f"Диапазон дат событий: {min_date} - {max_date}")
            days_span = (max_date - min_date).days if hasattr(max_date, '__sub__') else None
            if days_span:
                print(f"Период покрытия событий: {days_span} дней")
        
        if min_lead_ts and max_lead_ts:
            min_lead_dt = datetime.fromtimestamp(min_lead_ts) if isinstance(min_lead_ts, (int, float)) else min_lead_ts
            max_lead_dt = datetime.fromtimestamp(max_lead_ts) if isinstance(max_lead_ts, (int, float)) else max_lead_ts
            print(f"Диапазон создания лидов: {min_lead_dt.date()} - {max_lead_dt.date()}")
            if isinstance(min_lead_ts, (int, float)) and isinstance(max_lead_ts, (int, float)):
                days_span_leads = (max_lead_ts - min_lead_ts) / 86400
                print(f"Период создания лидов: {days_span_leads:.0f} дней")
        print()
        
        # 3. Статистика по типам событий
        print("📋 СТАТИСТИКА ПО ТИПАМ СОБЫТИЙ")
        print("-" * 80)
        
        event_types = db.query(
            AmoEvent.event_type,
            func.count(AmoEvent.id).label('count')
        ).group_by(AmoEvent.event_type).order_by(func.count(AmoEvent.id).desc()).limit(10).all()
        
        for event_type, count in event_types:
            percentage = (count / total_events * 100) if total_events > 0 else 0
            print(f"  {event_type or '(не указан)'}: {count:,} ({percentage:.1f}%)")
        print()
        
        # 4. Статистика по датам (помесячно)
        print("📆 СТАТИСТИКА ПО МЕСЯЦАМ")
        print("-" * 80)
        
        monthly_stats = db.execute(text("""
            SELECT 
                strftime('%Y-%m', date_created) as month,
                COUNT(*) as event_count,
                COUNT(DISTINCT lead_id) as lead_count
            FROM amo_events
            WHERE date_created IS NOT NULL
            GROUP BY strftime('%Y-%m', date_created)
            ORDER BY month DESC
            LIMIT 12
        """))
        
        for row in monthly_stats:
            month, event_count, lead_count = row
            print(f"  {month}: {event_count:,} событий, {lead_count:,} лидов")
        print()
        
        # 5. SQL запросы для проверки
        print("🔍 SQL ЗАПРОСЫ ДЛЯ ПРОВЕРКИ")
        print("-" * 80)
        print("Для проверки в базе данных используйте следующие запросы:")
        print()
        print("-- Общее количество событий:")
        print("SELECT COUNT(*) FROM amo_events;")
        print()
        print("-- Количество уникальных лидов:")
        print("SELECT COUNT(DISTINCT lead_id) FROM amo_events WHERE lead_id IS NOT NULL;")
        print()
        print("-- Диапазон дат:")
        print("SELECT MIN(date_created), MAX(date_created) FROM amo_events;")
        print()
        print("-- Статистика по месяцам:")
        print("SELECT strftime('%Y-%m', date_created) as month, COUNT(*) as events")
        print("FROM amo_events WHERE date_created IS NOT NULL")
        print("GROUP BY month ORDER BY month DESC;")
        print()
        
        # 6. Итоговый вывод
        print("=" * 80)
        print("ИТОГОВЫЙ ВЫВОД")
        print("=" * 80)
        print(f"✅ Загружено в платформу:")
        print(f"   - Событий: {total_events:,}")
        print(f"   - Лидов: {total_leads:,}")
        if min_date and max_date:
            if hasattr(min_date, 'date'):
                print(f"   - Период покрытия: {min_date.date()} - {max_date.date()}")
            else:
                print(f"   - Период покрытия: {min_date} - {max_date}")
        print()
        print("📝 Источник данных: база данных платформы (таблица amo_events)")
        print("📝 Метод подсчёта: SQL COUNT/DISTINCT запросы")
        print()
        
        return {
            'total_events': total_events,
            'total_leads': total_leads,
            'min_date': min_date,
            'max_date': max_date
        }
        
    except Exception as e:
        print(f"❌ Ошибка при генерации отчёта: {e}")
        import traceback
        traceback.print_exc()
        return None
    finally:
        db.close()


if __name__ == "__main__":
    generate_data_report()

