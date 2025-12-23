"""
Проверка целостности данных после синхронизации
"""
import os
import sqlite3
from pathlib import Path

# Путь к БД
db_path = Path(__file__).parent / "crm_analytics.db"
abs_db_path = db_path.absolute()

print("=" * 80)
print("ПРОВЕРКА ЦЕЛОСТНОСТИ ДАННЫХ")
print("=" * 80)
print(f"CWD: {os.getcwd()}")
print(f"DB: {abs_db_path}")
print(f"DB exists: {db_path.exists()}")
print()

if not db_path.exists():
    print("[ERROR] Database file not found!")
    exit(1)

conn = sqlite3.connect(str(db_path))
cur = conn.cursor()

try:
    # 1. Базовые метрики
    print("1. БАЗОВЫЕ МЕТРИКИ:")
    print("-" * 80)
    
    leads_count = cur.execute("SELECT COUNT(DISTINCT lead_id) FROM amo_events WHERE lead_id IS NOT NULL").fetchone()[0]
    events_count = cur.execute("SELECT COUNT(*) FROM amo_events").fetchone()[0]
    event_ids_count = cur.execute("SELECT COUNT(DISTINCT event_id) FROM amo_events WHERE event_id IS NOT NULL").fetchone()[0]
    
    print(f"  Уникальных лидов (lead_id): {leads_count}")
    print(f"  Всего событий: {events_count}")
    print(f"  Уникальных event_id: {event_ids_count}")
    print()
    
    # 2. Проверка дублей
    print("2. ПРОВЕРКА ДУБЛЕЙ:")
    print("-" * 80)
    
    duplicates = cur.execute("""
        SELECT event_id, COUNT(*) as cnt 
        FROM amo_events 
        WHERE event_id IS NOT NULL
        GROUP BY event_id 
        HAVING cnt > 1 
        LIMIT 20
    """).fetchall()
    
    if duplicates:
        print(f"  [WARNING] Found {len(duplicates)} duplicates by event_id:")
        for event_id, cnt in duplicates[:10]:
            print(f"    event_id={event_id}: {cnt} records")
        if len(duplicates) > 10:
            print(f"    ... and {len(duplicates) - 10} more")
    else:
        print("  [OK] No duplicates by event_id found")
    print()
    
    # 3. Проверка lead_status_active
    print("3. ПРОВЕРКА lead_status_active:")
    print("-" * 80)
    
    invalid_status = cur.execute("""
        SELECT COUNT(*) 
        FROM amo_events 
        WHERE lead_status_active IS NOT NULL 
        AND typeof(lead_status_active) != 'integer'
    """).fetchone()[0]
    
    if invalid_status > 0:
        print(f"  [WARNING] Found {invalid_status} records with invalid lead_status_active type")
    else:
        print("  [OK] All lead_status_active have correct type (integer/boolean)")
    print()
    
    # 4. Проверка checkpoint
    print("4. ПРОВЕРКА CHECKPOINT:")
    print("-" * 80)
    
    try:
        # Проверка существования таблицы
        cur.execute("SELECT name FROM sqlite_master WHERE type='table' AND name='sync_state'")
        if not cur.fetchone():
            print("  [INFO] Table sync_state does not exist yet (will be created on first sync)")
        else:
            checkpoints = cur.execute("""
                SELECT sync_name, last_updated_at, updated_at 
                FROM sync_state 
                ORDER BY updated_at DESC
                LIMIT 5
            """).fetchall()
            
            if checkpoints:
                print(f"  Found {len(checkpoints)} checkpoint(s):")
                for sync_name, last_updated_at, updated_at in checkpoints:
                    print(f"    {sync_name}:")
                    print(f"      last_updated_at: {last_updated_at}")
                    print(f"      updated_at: {updated_at}")
            else:
                print("  [INFO] No checkpoints found")
    except Exception as e:
        print(f"  [WARNING] Error checking checkpoint: {e}")
    print()
    
    # 5. Статистика по датам
    print("5. СТАТИСТИКА ПО ДАТАМ:")
    print("-" * 80)
    
    date_stats = cur.execute("""
        SELECT 
            DATE(date_created) as date,
            COUNT(*) as events,
            COUNT(DISTINCT lead_id) as leads
        FROM amo_events
        WHERE date_created IS NOT NULL
        GROUP BY DATE(date_created)
        ORDER BY date DESC
        LIMIT 10
    """).fetchall()
    
    if date_stats:
        print("  Последние 10 дней:")
        for date, events, leads in date_stats:
            print(f"    {date}: {events} событий, {leads} лидов")
    print()
    
    # 6. Проверка наличия event_id
    print("6. ПРОВЕРКА НАЛИЧИЯ event_id:")
    print("-" * 80)
    
    missing_event_id = cur.execute("""
        SELECT COUNT(*) 
        FROM amo_events 
        WHERE event_id IS NULL OR event_id = ''
    """).fetchone()[0]
    
    if missing_event_id > 0:
        print(f"  [WARNING] Found {missing_event_id} events without event_id")
    else:
        print("  [OK] All events have event_id")
    print()
    
    print("=" * 80)
    print("ПРОВЕРКА ЗАВЕРШЕНА")
    print("=" * 80)
    
except Exception as e:
    print(f"[ERROR] Error during check: {e}")
    import traceback
    traceback.print_exc()
finally:
    conn.close()

