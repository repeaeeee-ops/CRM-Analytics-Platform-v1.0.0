"""
Скрипт для проверки реальных данных из API эндпоинта
Показывает значения проблемных полей: lead_responsible_user_group, contacts_id, contacts_phones
"""
import asyncio
import httpx
import json
from datetime import datetime

async def check_api_data():
    """Проверить реальные данные из API"""
    url = "http://localhost:8000/amo-events/live"
    
    print("=" * 80)
    print("ПРОВЕРКА РЕАЛЬНЫХ ДАННЫХ ИЗ API")
    print("=" * 80)
    print(f"URL: {url}")
    print()
    
    try:
        async with httpx.AsyncClient(timeout=30.0) as client:
            response = await client.get(url)
            
            if response.status_code != 200:
                print(f"❌ Ошибка HTTP {response.status_code}")
                print(f"Response: {response.text[:500]}")
                return
            
            data = response.json()
            events = data.get('events', [])
            
            print(f"✅ Получено {len(events)} событий")
            print(f"Источник: {data.get('source', 'unknown')}")
            print()
            
            if not events:
                print("⚠️  Нет событий в ответе")
                return
            
            # Показать первые 5 записей с проблемными полями
            print("=" * 80)
            print("ПЕРВЫЕ 5 ЗАПИСЕЙ (проблемные поля):")
            print("=" * 80)
            
            for i, event in enumerate(events[:5], 1):
                print(f"\n📋 Запись #{i}:")
                print(f"  lead_id: {event.get('lead_id')}")
                print(f"  lead_name: {event.get('lead_name', 'N/A')[:50]}")
                print()
                print(f"  🔍 lead_responsible_user_group:")
                print(f"     Значение: {event.get('lead_responsible_user_group')}")
                print(f"     Тип: {type(event.get('lead_responsible_user_group')).__name__}")
                print(f"     lead_responsible_user_id: {event.get('lead_responsible_user_id')}")
                print()
                print(f"  🔍 contacts_id:")
                print(f"     Значение: {event.get('contacts_id')}")
                print(f"     Тип: {type(event.get('contacts_id')).__name__}")
                print()
                print(f"  🔍 contacts_phones:")
                print(f"     Значение: {event.get('contacts_phones')}")
                print(f"     Тип: {type(event.get('contacts_phones')).__name__}")
                print()
                print(f"  📅 lead_updated_at: {event.get('lead_updated_at')}")
                if event.get('lead_updated_at'):
                    dt = datetime.fromtimestamp(event.get('lead_updated_at'))
                    print(f"     Дата: {dt.strftime('%Y-%m-%d %H:%M:%S')}")
                print("-" * 80)
            
            # Статистика по проблемным полям
            print("\n" + "=" * 80)
            print("СТАТИСТИКА:")
            print("=" * 80)
            
            # lead_responsible_user_group
            group_values = {}
            for event in events:
                group = event.get('lead_responsible_user_group')
                if group:
                    group_values[group] = group_values.get(group, 0) + 1
            
            print(f"\n📊 lead_responsible_user_group (уникальные значения):")
            for group, count in sorted(group_values.items(), key=lambda x: x[1], reverse=True)[:10]:
                print(f"  {group}: {count} раз")
            
            # contacts_id
            contact_ids = [e.get('contacts_id') for e in events if e.get('contacts_id')]
            print(f"\n📊 contacts_id:")
            print(f"  Всего с contacts_id: {len(contact_ids)}")
            if contact_ids:
                print(f"  Примеры: {contact_ids[:5]}")
                # Проверить, являются ли они числами
                numeric_count = sum(1 for cid in contact_ids if isinstance(cid, (int, float)) and not isinstance(cid, bool))
                print(f"  Числовые ID: {numeric_count}/{len(contact_ids)}")
            
            # contacts_phones
            phones = [e.get('contacts_phones') for e in events if e.get('contacts_phones')]
            print(f"\n📊 contacts_phones:")
            print(f"  Всего с contacts_phones: {len(phones)}")
            if phones:
                print(f"  Примеры (первые 5):")
                for phone in phones[:5]:
                    print(f"    - {phone}")
            
            # Проверка сортировки по дате
            print(f"\n📅 Проверка сортировки по lead_updated_at:")
            timestamps = [e.get('lead_updated_at') for e in events if e.get('lead_updated_at')]
            if timestamps:
                print(f"  Первая запись (самая новая): {datetime.fromtimestamp(timestamps[0]).strftime('%Y-%m-%d %H:%M:%S')}")
                print(f"  Последняя запись (самая старая): {datetime.fromtimestamp(timestamps[-1]).strftime('%Y-%m-%d %H:%M:%S')}")
                # Проверить, что они отсортированы по убыванию
                is_sorted = all(timestamps[i] >= timestamps[i+1] for i in range(len(timestamps)-1))
                print(f"  Отсортировано по убыванию: {'✅ ДА' if is_sorted else '❌ НЕТ'}")
            
    except Exception as e:
        print(f"❌ Ошибка: {e}")
        import traceback
        traceback.print_exc()

if __name__ == "__main__":
    asyncio.run(check_api_data())

