"""
Диагностика данных из AmoCRM API
Проверяет правильность маппинга полей после исправлений
"""
import asyncio
import sys
import os
sys.path.insert(0, os.path.dirname(__file__))

from app.services.amo_auth_service import AmoAuthService
from app.services.amo_service import AmoService
from app.services.amo_events_service import AmoEventsService
from app.database import SessionLocal
from datetime import datetime

async def diagnose():
    """Диагностика данных из AmoCRM API"""
    print("=" * 80)
    print("ДИАГНОСТИКА ДАННЫХ ИЗ AMOCRM API")
    print("=" * 80)
    print()
    
    # Инициализация сервисов
    db = SessionLocal()
    auth_service = AmoAuthService()
    amo_service = AmoService(auth_service)
    events_service = AmoEventsService(db, amo_service)
    
    try:
        # Загрузка справочников
        print("1. Загрузка справочников (пользователи, группы, воронки)...")
        await events_service.load_reference_dictionaries()
        print(f"   [OK] Загружено пользователей: {len(events_service.users_cache)}")
        print(f"   [OK] Загружено групп: {len(events_service.groups_cache)}")
        print(f"   [OK] Загружено групп пользователей: {len(events_service.users_groups_cache)}")
        print()
        
        # Получение лидов из AmoCRM
        print("2. Получение лидов из AmoCRM API (2025-11-01 до сегодня, лимит 200)...")
        leads = await amo_service.get_last_200_leads()
        print(f"   [OK] Получено лидов: {len(leads)}")
        print()
        
        if not leads:
            print("   [WARNING] Нет лидов в указанном периоде")
            return
        
        # Трансформация первых 5 лидов
        print("3. Трансформация первых 5 лидов в события (92 поля)...")
        print("-" * 80)
        
        events = []
        for i, lead in enumerate(leads[:5], 1):
            try:
                lead_id = lead.get('id')
                print(f"\nЛид #{i} (ID: {lead_id}):")
                
                # Создаем минимальный event dict
                event_dict = {
                    'id': None,
                    'created_at': lead.get('updated_at') or lead.get('created_at'),
                    'note_type': 'lead_updated',
                    'created_by': lead.get('responsible_user_id'),
                }
                
                # Трансформируем
                event_dto = await events_service.transform_amo_data_to_event(lead, event_dict)
                
                if event_dto:
                    events.append(event_dto)
                    
                    # Проверка критичных полей
                    print(f"  lead_id: {event_dto.get('lead_id')}")
                    print(f"  lead_responsible_user_id: {event_dto.get('lead_responsible_user_id')}")
                    print(f"  lead_responsible_user_group: {event_dto.get('lead_responsible_user_group')} (тип: {type(event_dto.get('lead_responsible_user_group')).__name__})")
                    print(f"  contacts_id: {event_dto.get('contacts_id')} (тип: {type(event_dto.get('contacts_id')).__name__})")
                    print(f"  contacts_phones: {event_dto.get('contacts_phones')} (тип: {type(event_dto.get('contacts_phones')).__name__})")
                    
                    if event_dto.get('lead_updated_at'):
                        dt = datetime.fromtimestamp(event_dto.get('lead_updated_at'))
                        print(f"  lead_updated_at: {dt.strftime('%Y-%m-%d %H:%M:%S')}")
                    
                    # Проверка правильности данных
                    issues = []
                    if event_dto.get('lead_responsible_user_group'):
                        group = event_dto.get('lead_responsible_user_group')
                        if isinstance(group, (int, float)) or (isinstance(group, str) and group.isdigit()):
                            issues.append(f"lead_responsible_user_group - это ID ({group}), а не название группы")
                    
                    if event_dto.get('contacts_id'):
                        contact_id = event_dto.get('contacts_id')
                        if isinstance(contact_id, str) and ('+' in contact_id or 'p:' in contact_id):
                            issues.append(f"contacts_id - это телефон ({contact_id}), а не ID контакта")
                    
                    if issues:
                        print(f"  [ERROR] Проблемы:")
                        for issue in issues:
                            print(f"    - {issue}")
                    else:
                        print(f"  [OK] Все поля корректны")
                else:
                    print(f"  [WARNING] Не удалось трансформировать лид")
                    
            except Exception as e:
                print(f"  [ERROR] Ошибка трансформации: {e}")
                continue
        
        print()
        print("=" * 80)
        print("ИТОГОВАЯ СТАТИСТИКА:")
        print("=" * 80)
        print(f"Всего лидов получено: {len(leads)}")
        print(f"Успешно трансформировано: {len(events)}")
        print()
        
        # Проверка дат
        if events:
            dates = [e.get('lead_updated_at') for e in events if e.get('lead_updated_at')]
            if dates:
                min_date = datetime.fromtimestamp(min(dates))
                max_date = datetime.fromtimestamp(max(dates))
                print(f"Диапазон дат:")
                print(f"  Минимальная: {min_date.strftime('%Y-%m-%d %H:%M:%S')}")
                print(f"  Максимальная: {max_date.strftime('%Y-%m-%d %H:%M:%S')}")
                
                # Проверка, что даты в нужном диапазоне
                nov_2025_start = datetime(2025, 11, 1).timestamp()
                now = datetime.now().timestamp()
                dates_in_range = [d for d in dates if nov_2025_start <= d <= now]
                print(f"  Дат в диапазоне 2025-11-01 .. сегодня: {len(dates_in_range)}/{len(dates)}")
        
    except Exception as e:
        print(f"[ERROR] Ошибка диагностики: {e}")
        import traceback
        traceback.print_exc()
    finally:
        db.close()

if __name__ == "__main__":
    asyncio.run(diagnose())

