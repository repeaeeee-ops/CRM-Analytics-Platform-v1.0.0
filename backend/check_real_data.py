"""
Проверка реальных данных из БД
Показывает фактические значения полей: lead_responsible_user_group, contacts_id, contacts_phones
"""
import sys
import os
sys.path.insert(0, os.path.dirname(__file__))

from sqlalchemy import create_engine, text
from sqlalchemy.orm import sessionmaker
from dotenv import load_dotenv
import json
from datetime import datetime

load_dotenv()

# Подключение к БД
DATABASE_URL = os.getenv("DATABASE_URL", "postgresql://user:password@localhost:5432/crm_analytics")
engine = create_engine(DATABASE_URL)
Session = sessionmaker(bind=engine)
session = Session()

print("=" * 80)
print("ПРОВЕРКА РЕАЛЬНЫХ ДАННЫХ ИЗ БД")
print("=" * 80)
print()

# Проверка 1: Структура таблицы и реальные значения
print("1. ПРОВЕРКА СТРУКТУРЫ И РЕАЛЬНЫХ ЗНАЧЕНИЙ:")
print("-" * 80)

query = text("""
SELECT 
    id,
    lead_id,
    lead_responsible_user_id,
    lead_responsible_user_group,
    contacts_id,
    contacts_phones,
    lead_created_at,
    lead_updated_at,
    date_created
FROM amo_events
ORDER BY lead_updated_at DESC NULLS LAST, date_created DESC
LIMIT 10;
""")

result = session.execute(query)
rows = result.fetchall()

if not rows:
    print("[WARNING] Нет данных в таблице amo_events")
else:
    print(f"[OK] Найдено {len(rows)} записей (последние по дате)")
    print()
    
    for i, row in enumerate(rows, 1):
        print(f"Запись #{i} (ID: {row.id}, lead_id: {row.lead_id}):")
        print(f"  lead_responsible_user_id: {row.lead_responsible_user_id}")
        print(f"  lead_responsible_user_group: {row.lead_responsible_user_group} (тип: {type(row.lead_responsible_user_group).__name__})")
        print(f"  contacts_id: {row.contacts_id} (тип: {type(row.contacts_id).__name__})")
        print(f"  contacts_phones: {row.contacts_phones} (тип: {type(row.contacts_phones).__name__})")
        if row.lead_updated_at:
            dt = datetime.fromtimestamp(row.lead_updated_at)
            print(f"  lead_updated_at: {row.lead_updated_at} -> {dt.strftime('%Y-%m-%d %H:%M:%S')}")
        if row.lead_created_at:
            dt = datetime.fromtimestamp(row.lead_created_at)
            print(f"  lead_created_at: {row.lead_created_at} -> {dt.strftime('%Y-%m-%d %H:%M:%S')}")
        print("-" * 80)

# Проверка 2: Статистика по проблемным полям
print()
print("2. СТАТИСТИКА ПО ПРОБЛЕМНЫМ ПОЛЯМ:")
print("-" * 80)

# lead_responsible_user_group - сколько ID vs названий
query_group = text("""
SELECT 
    CASE 
        WHEN lead_responsible_user_group ~ '^[0-9]+$' THEN 'ID (число)'
        WHEN lead_responsible_user_group LIKE 'Group_%' THEN 'ID (Group_XXX)'
        ELSE 'Название группы'
    END as group_type,
    COUNT(*) as count
FROM amo_events
WHERE lead_responsible_user_group IS NOT NULL
GROUP BY group_type
ORDER BY count DESC;
""")

result = session.execute(query_group)
print("lead_responsible_user_group:")
for row in result:
    print(f"  {row.group_type}: {row.count} записей")

# contacts_id - сколько числовых ID vs телефонов
query_contact_id = text("""
SELECT 
    CASE 
        WHEN contacts_id IS NULL THEN 'NULL'
        WHEN contacts_id::text ~ '^[0-9]+$' AND contacts_id < 1000000000 THEN 'ID (число)'
        WHEN contacts_id::text LIKE '+%' OR contacts_id::text LIKE 'p:%' THEN 'Телефон'
        ELSE 'Другое'
    END as contact_id_type,
    COUNT(*) as count
FROM amo_events
GROUP BY contact_id_type
ORDER BY count DESC;
""")

result = session.execute(query_contact_id)
print()
print("contacts_id:")
for row in result:
    print(f"  {row.contact_id_type}: {row.count} записей")

# contacts_phones - сколько пустых vs заполненных
query_phones = text("""
SELECT 
    CASE 
        WHEN contacts_phones IS NULL THEN 'NULL'
        WHEN contacts_phones = '' THEN 'Пустая строка'
        WHEN contacts_phones LIKE '+%' AND LENGTH(contacts_phones) > 5 THEN 'Телефон(ы)'
        ELSE 'Другое'
    END as phones_type,
    COUNT(*) as count
FROM amo_events
GROUP BY phones_type
ORDER BY count DESC;
""")

result = session.execute(query_phones)
print()
print("contacts_phones:")
for row in result:
    print(f"  {row.phones_type}: {row.count} записей")

# Проверка 3: Лиды за декабрь
print()
print("3. ПРОВЕРКА ЛИДОВ ЗА ДЕКАБРЬ:")
print("-" * 80)

# Минимальная и максимальная дата
query_dates = text("""
SELECT 
    MIN(lead_created_at) as min_created,
    MAX(lead_created_at) as max_created,
    MIN(lead_updated_at) as min_updated,
    MAX(lead_updated_at) as max_updated
FROM amo_events
WHERE lead_created_at IS NOT NULL OR lead_updated_at IS NOT NULL;
""")

result = session.execute(query_dates)
row = result.fetchone()
if row:
    print("Диапазон дат в БД:")
    if row.min_created:
        dt = datetime.fromtimestamp(row.min_created)
        print(f"  Минимальная lead_created_at: {dt.strftime('%Y-%m-%d %H:%M:%S')}")
    if row.max_created:
        dt = datetime.fromtimestamp(row.max_created)
        print(f"  Максимальная lead_created_at: {dt.strftime('%Y-%m-%d %H:%M:%S')}")
    if row.min_updated:
        dt = datetime.fromtimestamp(row.min_updated)
        print(f"  Минимальная lead_updated_at: {dt.strftime('%Y-%m-%d %H:%M:%S')}")
    if row.max_updated:
        dt = datetime.fromtimestamp(row.max_updated)
        print(f"  Максимальная lead_updated_at: {dt.strftime('%Y-%m-%d %H:%M:%S')}")

# Лиды за декабрь 2024
dec_2024_start = int(datetime(2024, 12, 1).timestamp())
dec_2024_end = int(datetime(2024, 12, 31, 23, 59, 59).timestamp())

query_dec = text("""
SELECT COUNT(*) as count
FROM amo_events
WHERE (lead_created_at >= :start AND lead_created_at <= :end)
   OR (lead_updated_at >= :start AND lead_updated_at <= :end);
""")

result = session.execute(query_dec, {"start": dec_2024_start, "end": dec_2024_end})
row = result.fetchone()
print()
print(f"Лидов за декабрь 2024: {row.count if row else 0}")

# Лиды за ноябрь 2024 для сравнения
nov_2024_start = int(datetime(2024, 11, 1).timestamp())
nov_2024_end = int(datetime(2024, 11, 30, 23, 59, 59).timestamp())

result = session.execute(query_dec, {"start": nov_2024_start, "end": nov_2024_end})
row = result.fetchone()
print(f"Лидов за ноябрь 2024: {row.count if row else 0}")

session.close()
print()
print("=" * 80)
print("ПРОВЕРКА ЗАВЕРШЕНА")
print("=" * 80)
