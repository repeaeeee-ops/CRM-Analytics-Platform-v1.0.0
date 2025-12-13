"""
Скрипт для проверки конфликтов и дубликатов в базе данных
"""
import sys
from pathlib import Path
sys.path.insert(0, str(Path(__file__).parent))

from sqlalchemy import func
from app.database import SessionLocal
from app.models.amo_event import AmoEvent

def check_conflicts():
    """Проверить конфликты и дубликаты в базе данных"""
    print("=" * 70)
    print("🔍 ПРОВЕРКА КОНФЛИКТОВ В БАЗЕ ДАННЫХ")
    print("=" * 70)
    print()
    
    db = SessionLocal()
    try:
        # Проверка дубликатов по event_id
        print("📋 Проверка дубликатов по event_id...")
        duplicates = db.query(
            AmoEvent.event_id,
            func.count(AmoEvent.id).label('count')
        ).group_by(AmoEvent.event_id).having(func.count(AmoEvent.id) > 1).all()
        
        if duplicates:
            print(f"   ❌ Найдено {len(duplicates)} дубликатов event_id:")
            for dup in duplicates[:10]:  # Показать первые 10
                print(f"      event_id: {dup[0]}, количество: {dup[1]}")
            if len(duplicates) > 10:
                print(f"      ... и еще {len(duplicates) - 10} дубликатов")
        else:
            print("   ✅ Дубликатов по event_id не найдено")
        
        print()
        
        # Проверка событий без event_id
        print("📋 Проверка событий без event_id...")
        events_without_id = db.query(AmoEvent).filter(
            (AmoEvent.event_id == None) | (AmoEvent.event_id == '')
        ).count()
        
        if events_without_id > 0:
            print(f"   ⚠️  Найдено {events_without_id} событий без event_id")
        else:
            print("   ✅ Все события имеют event_id")
        
        print()
        
        # Статистика по событиям
        print("📊 СТАТИСТИКА:")
        total_events = db.query(func.count(AmoEvent.id)).scalar()
        print(f"   Всего событий: {total_events}")
        
        unique_event_ids = db.query(func.count(func.distinct(AmoEvent.event_id))).scalar()
        print(f"   Уникальных event_id: {unique_event_ids}")
        
        if total_events > 0:
            print(f"   Дубликатов: {total_events - unique_event_ids}")
        
        print()
        
        # Проверка событий с одинаковым lead_id и временем
        print("📋 Проверка потенциальных дубликатов по lead_id и времени...")
        potential_dups = db.query(
            AmoEvent.lead_id,
            AmoEvent.event_created_at,
            func.count(AmoEvent.id).label('count')
        ).filter(
            AmoEvent.lead_id != None
        ).group_by(
            AmoEvent.lead_id,
            AmoEvent.event_created_at
        ).having(func.count(AmoEvent.id) > 1).limit(10).all()
        
        if potential_dups:
            print(f"   ⚠️  Найдено {len(potential_dups)} групп потенциальных дубликатов:")
            for dup in potential_dups[:5]:
                print(f"      lead_id: {dup[0]}, время: {dup[1]}, количество: {dup[2]}")
        else:
            print("   ✅ Потенциальных дубликатов не найдено")
        
        print()
        
        if duplicates or events_without_id > 0:
            print("=" * 70)
            print("⚠️  ОБНАРУЖЕНЫ ПРОБЛЕМЫ В БАЗЕ ДАННЫХ")
            print("=" * 70)
            print()
            print("Рекомендуется:")
            print("1. Удалить дубликаты вручную")
            print("2. Проверить логику генерации event_id")
            print("3. Запустить синхронизацию заново")
            return False
        else:
            print("=" * 70)
            print("✅ КОНФЛИКТОВ НЕ ОБНАРУЖЕНО")
            print("=" * 70)
            return True
            
    except Exception as e:
        print(f"❌ Ошибка при проверке: {e}")
        import traceback
        traceback.print_exc()
        return False
    finally:
        db.close()

if __name__ == "__main__":
    success = check_conflicts()
    sys.exit(0 if success else 1)

