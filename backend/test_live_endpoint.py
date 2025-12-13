"""
Тестовый скрипт для проверки нового эндпоинта /amo-events/live
Показывает реальные данные, которые возвращает эндпоинт
"""
import sys
import io
import asyncio
import httpx
import json
from datetime import datetime

# Исправление кодировки для Windows
sys.stdout = io.TextIOWrapper(sys.stdout.buffer, encoding='utf-8')
sys.stderr = io.TextIOWrapper(sys.stderr.buffer, encoding='utf-8')


async def test_live_endpoint():
    """Тестирует новый эндпоинт /amo-events/live"""
    print("=" * 80)
    print("🧪 ТЕСТИРОВАНИЕ ЭНДПОИНТА /amo-events/live")
    print("=" * 80)
    print()
    
    url = "http://localhost:8000/amo-events/live"
    
    try:
        print(f"📡 Запрос к: {url}")
        print()
        
        async with httpx.AsyncClient(timeout=60.0) as client:
            response = await client.get(url)
            
            if response.status_code != 200:
                print(f"❌ Ошибка HTTP {response.status_code}")
                print(f"Ответ: {response.text[:500]}")
                return
            
            data = response.json()
            
            print("✅ Успешный ответ от API")
            print()
            print(f"📊 Статистика:")
            print(f"  - Всего событий: {data.get('total', 0)}")
            print(f"  - Лимит: {data.get('limit', 0)}")
            print(f"  - Источник: {data.get('source', 'unknown')}")
            print(f"  - Есть еще данные: {data.get('has_more', False)}")
            print()
            
            events = data.get('events', [])
            
            if not events:
                print("⚠️  Нет событий в ответе")
                return
            
            print(f"📋 Показываю первые 3 события:")
            print()
            
            for idx, event in enumerate(events[:3], 1):
                print(f"--- Событие #{idx} ---")
                print(f"  lead_id: {event.get('lead_id')}")
                print(f"  lead_name: {event.get('lead_name', 'N/A')[:50]}")
                print(f"  lead_updated_at: {event.get('lead_updated_at')}")
                print(f"  lead_responsible_user_name: {event.get('lead_responsible_user_name')}")
                print(f"  lead_responsible_user_group: {event.get('lead_responsible_user_group')} (type: {type(event.get('lead_responsible_user_group')).__name__})")
                print(f"  contacts_id: {event.get('contacts_id')} (type: {type(event.get('contacts_id')).__name__})")
                print(f"  contacts_phones: {event.get('contacts_phones')} (type: {type(event.get('contacts_phones')).__name__})")
                print(f"  lead_source: {event.get('lead_source')}")
                print(f"  lead_status_name: {event.get('lead_status_name')}")
                print(f"  lead_pipeline_name: {event.get('lead_pipeline_name')}")
                print()
            
            # Проверка проблемных полей
            print("🔍 ПРОВЕРКА ПРОБЛЕМНЫХ ПОЛЕЙ:")
            print()
            
            issues = {
                'lead_responsible_user_group_is_id': 0,
                'contacts_id_is_phone': 0,
                'contacts_phones_is_bool': 0,
                'correct': 0
            }
            
            for event in events:
                group = event.get('lead_responsible_user_group')
                contact_id = event.get('contacts_id')
                phones = event.get('contacts_phones')
                
                # Проверка lead_responsible_user_group
                if group:
                    if isinstance(group, (int, float)) or (isinstance(group, str) and group.isdigit()):
                        issues['lead_responsible_user_group_is_id'] += 1
                    else:
                        issues['correct'] += 1
                
                # Проверка contacts_id
                if contact_id:
                    if isinstance(contact_id, str) and ('+' in contact_id or contact_id.replace(' ', '').replace('-', '').isdigit() and len(contact_id) > 8):
                        issues['contacts_id_is_phone'] += 1
                    elif isinstance(contact_id, int):
                        issues['correct'] += 1
                
                # Проверка contacts_phones
                if phones:
                    if isinstance(phones, bool):
                        issues['contacts_phones_is_bool'] += 1
                    elif isinstance(phones, str) and phones:
                        issues['correct'] += 1
            
            print(f"  ✅ Правильных записей: {issues['correct']}")
            if issues['lead_responsible_user_group_is_id'] > 0:
                print(f"  ⚠️  lead_responsible_user_group содержит ID: {issues['lead_responsible_user_group_is_id']}")
            if issues['contacts_id_is_phone'] > 0:
                print(f"  ⚠️  contacts_id содержит телефон: {issues['contacts_id_is_phone']}")
            if issues['contacts_phones_is_bool'] > 0:
                print(f"  ⚠️  contacts_phones содержит bool: {issues['contacts_phones_is_bool']}")
            print()
            
            # Показываем полный JSON первого события для детального анализа
            print("📄 ПОЛНЫЙ JSON ПЕРВОГО СОБЫТИЯ (первые 2000 символов):")
            print()
            first_event_json = json.dumps(events[0], indent=2, ensure_ascii=False)
            print(first_event_json[:2000])
            if len(first_event_json) > 2000:
                print("... (обрезано)")
            print()
            
            print("=" * 80)
            print("✅ ТЕСТИРОВАНИЕ ЗАВЕРШЕНО")
            print("=" * 80)
            
    except httpx.TimeoutException:
        print("❌ Таймаут запроса (более 60 секунд)")
        print("   Возможно, AmoCRM API медленно отвечает")
    except Exception as e:
        print(f"❌ Ошибка: {e}")
        import traceback
        traceback.print_exc()


if __name__ == "__main__":
    asyncio.run(test_live_endpoint())

