"""
Проверка реального ответа API эндпоинта
"""
import requests
import json
from datetime import datetime

print("=" * 80)
print("ПРОВЕРКА РЕАЛЬНОГО ОТВЕТА API")
print("=" * 80)
print()

# Проверка эндпоинта /amo-events (из БД)
print("1. Эндпоинт /amo-events (из БД):")
print("-" * 80)
try:
    response = requests.get("http://localhost:8000/amo-events?limit=5", timeout=10)
    if response.status_code == 200:
        data = response.json()
        print(f"[OK] Статус: {response.status_code}")
        print(f"[OK] Всего событий: {data.get('total', 0)}")
        print(f"[OK] Источник: {data.get('source', 'unknown')}")
        print(f"[OK] Загружено: {len(data.get('events', []))}")
        print()
        
        if data.get('events'):
            for i, event in enumerate(data['events'][:3], 1):
                print(f"Событие #{i} (lead_id: {event.get('lead_id')}):")
                print(f"  lead_responsible_user_group: {event.get('lead_responsible_user_group')} (тип: {type(event.get('lead_responsible_user_group')).__name__})")
                print(f"  contacts_id: {event.get('contacts_id')} (тип: {type(event.get('contacts_id')).__name__})")
                print(f"  contacts_phones: {event.get('contacts_phones')} (тип: {type(event.get('contacts_phones')).__name__})")
                if event.get('lead_updated_at'):
                    dt = datetime.fromtimestamp(event.get('lead_updated_at'))
                    print(f"  lead_updated_at: {dt.strftime('%Y-%m-%d %H:%M:%S')}")
                print("-" * 80)
    else:
        print(f"[ERROR] Статус: {response.status_code}")
        print(f"Ответ: {response.text[:200]}")
except Exception as e:
    print(f"[ERROR] Ошибка: {e}")

print()
print("2. Эндпоинт /amo-events/live (из AmoCRM):")
print("-" * 80)
try:
    response = requests.get("http://localhost:8000/amo-events/live", timeout=30)
    if response.status_code == 200:
        data = response.json()
        print(f"[OK] Статус: {response.status_code}")
        print(f"[OK] Всего событий: {data.get('total', 0)}")
        print(f"[OK] Источник: {data.get('source', 'unknown')}")
        print(f"[OK] Загружено: {len(data.get('events', []))}")
        print()
        
        if data.get('events'):
            for i, event in enumerate(data['events'][:3], 1):
                print(f"Событие #{i} (lead_id: {event.get('lead_id')}):")
                print(f"  lead_responsible_user_group: {event.get('lead_responsible_user_group')} (тип: {type(event.get('lead_responsible_user_group')).__name__})")
                print(f"  contacts_id: {event.get('contacts_id')} (тип: {type(event.get('contacts_id')).__name__})")
                print(f"  contacts_phones: {event.get('contacts_phones')} (тип: {type(event.get('contacts_phones')).__name__})")
                if event.get('lead_updated_at'):
                    dt = datetime.fromtimestamp(event.get('lead_updated_at'))
                    print(f"  lead_updated_at: {dt.strftime('%Y-%m-%d %H:%M:%S')}")
                print("-" * 80)
    else:
        print(f"[ERROR] Статус: {response.status_code}")
        print(f"Ответ: {response.text[:200]}")
except Exception as e:
    print(f"[ERROR] Ошибка: {e}")

print()
print("=" * 80)
print("ПРОВЕРКА ЗАВЕРШЕНА")
print("=" * 80)

