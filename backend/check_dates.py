"""
Проверка дат в БД - почему нет лидов за декабрь
"""
import sys
import os
sys.path.insert(0, os.path.dirname(__file__))

from sqlalchemy import create_engine, text
from sqlalchemy.orm import sessionmaker
from dotenv import load_dotenv
from datetime import datetime

load_dotenv()

DATABASE_URL = os.getenv("DATABASE_URL", "postgresql://user:password@localhost:5432/crm_analytics")
engine = create_engine(DATABASE_URL)
Session = sessionmaker(bind=engine)
session = Session()

print("=" * 80)
print("ПРОВЕРКА ДАТ В БД")
print("=" * 80)
print()

# Проверка диапазона дат
query = text("""
SELECT 
    MIN(lead_created_at) as min_created,
    MAX(lead_created_at) as max_created,
    MIN(lead_updated_at) as min_updated,
    MAX(lead_updated_at) as max_updated,
    COUNT(*) as total
FROM amo_events
WHERE lead_created_at IS NOT NULL OR lead_updated_at IS NOT NULL;
""")

result = session.execute(query)
row = result.fetchone()

if row:
    print(f"Всего записей: {row.total}")
    print()
    
    if row.min_created:
        dt = datetime.fromtimestamp(row.min_created)
        print(f"Минимальная lead_created_at: {dt.strftime('%Y-%m-%d %H:%M:%S')}")
    if row.max_created:
        dt = datetime.fromtimestamp(row.max_created)
        print(f"Максимальная lead_created_at: {dt.strftime('%Y-%m-%d %H:%M:%S')}")
    if row.min_updated:
        dt = datetime.fromtimestamp(row.min_updated)
        print(f"Минимальная lead_updated_at: {dt.strftime('%Y-%m-%d %H:%M:%S')}")
    if row.max_updated:
        dt = datetime.fromtimestamp(row.max_updated)
        print(f"Максимальная lead_updated_at: {dt.strftime('%Y-%m-%d %H:%M:%S')}")

print()
print("Распределение по месяцам (по lead_updated_at):")
print("-" * 80)

query_months = text("""
SELECT 
    TO_CHAR(TO_TIMESTAMP(lead_updated_at), 'YYYY-MM') as month,
    COUNT(*) as count
FROM amo_events
WHERE lead_updated_at IS NOT NULL
GROUP BY month
ORDER BY month DESC
LIMIT 12;
""")

result = session.execute(query_months)
for row in result:
    print(f"  {row.month}: {row.count} записей")

print()
print("Проверка декабря 2024:")
print("-" * 80)

# Декабрь 2024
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
print(f"Лидов за декабрь 2024: {row.count if row else 0}")

# Ноябрь 2024
nov_2024_start = int(datetime(2024, 11, 1).timestamp())
nov_2024_end = int(datetime(2024, 11, 30, 23, 59, 59).timestamp())

result = session.execute(query_dec, {"start": nov_2024_start, "end": nov_2024_end})
row = result.fetchone()
print(f"Лидов за ноябрь 2024: {row.count if row else 0}")

# Январь 2025
jan_2025_start = int(datetime(2025, 1, 1).timestamp())
jan_2025_end = int(datetime(2025, 1, 31, 23, 59, 59).timestamp())

result = session.execute(query_dec, {"start": jan_2025_start, "end": jan_2025_end})
row = result.fetchone()
print(f"Лидов за январь 2025: {row.count if row else 0}")

# Последние 10 записей по дате
print()
print("Последние 10 записей по lead_updated_at:")
print("-" * 80)

query_last = text("""
SELECT 
    lead_id,
    lead_updated_at,
    lead_created_at,
    date_created
FROM amo_events
WHERE lead_updated_at IS NOT NULL
ORDER BY lead_updated_at DESC
LIMIT 10;
""")

result = session.execute(query_last)
for row in result:
    if row.lead_updated_at:
        dt = datetime.fromtimestamp(row.lead_updated_at)
        print(f"  lead_id: {row.lead_id}, updated_at: {dt.strftime('%Y-%m-%d %H:%M:%S')}")

session.close()
print()
print("=" * 80)

