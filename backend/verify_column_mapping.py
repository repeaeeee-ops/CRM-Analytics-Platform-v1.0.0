"""
Проверка соответствия данных колонкам - выводим реальные данные из API
"""
import sys
import io
import json
from app.database import SessionLocal
from app.models.amo_event import AmoEvent
from sqlalchemy import desc, nullslast

# Исправление кодировки для Windows
sys.stdout = io.TextIOWrapper(sys.stdout.buffer, encoding='utf-8')
sys.stderr = io.TextIOWrapper(sys.stderr.buffer, encoding='utf-8')

def main():
    db = SessionLocal()
    try:
        print("=" * 120)
        print("РЕАЛЬНЫЕ ДАННЫЕ ИЗ API (последние 200 записей)")
        print("=" * 120)
        print()
        
        # Симулируем запрос API точно так же, как в роутере
        query = db.query(AmoEvent)
        
        # Сортировка как в API
        query = query.order_by(
            nullslast(desc(AmoEvent.lead_updated_at)),
            nullslast(desc(AmoEvent.event_created_at)),
            desc(AmoEvent.date_created)
        )
        
        # Лимит как в API
        events = query.limit(200).all()
        
        print(f"Всего записей: {len(events)}")
        print()
        print("Первые 10 записей из API response (JSON формат):")
        print("-" * 120)
        print()
        
        for idx, event in enumerate(events[:10], 1):
            d = event.to_dict()
            print(f"Запись #{idx}:")
            print(f"  event_id: {d.get('event_id')}")
            print(f"  lead_id: {d.get('lead_id')}")
            print(f"  event_old_status_id: {d.get('event_old_status_id')}")
            print(f"  lead_source: {d.get('lead_source')}")
            print(f"  lead_responsible_user_group: {d.get('lead_responsible_user_group')} (type: {type(d.get('lead_responsible_user_group')).__name__})")
            print(f"  contacts_id: {d.get('contacts_id')} (type: {type(d.get('contacts_id')).__name__})")
            print(f"  contacts_phones: {d.get('contacts_phones')} (type: {type(d.get('contacts_phones')).__name__})")
            print()
        
        print("=" * 120)
        print("ПРОВЕРКА НА ПРОБЛЕМЫ В ПОСЛЕДНИХ 200:")
        print("=" * 120)
        print()
        
        problems_found = False
        
        # Проверяем все 200 записей
        for event in events:
            d = event.to_dict()
            
            # Проверка lead_responsible_user_group
            group = d.get('lead_responsible_user_group')
            if group:
                group_str = str(group)
                # ID обычно начинается с 397 и имеет 8+ цифр
                if (group_str.isdigit() and len(group_str) >= 8) or (group_str.startswith('397') and len(group_str) >= 8):
                    if not problems_found:
                        print("❌ НАЙДЕНЫ ПРОБЛЕМЫ:")
                        problems_found = True
                    print(f"  lead_responsible_user_group содержит ID: event_id={d.get('event_id')}, group={group_str}")
            
            # Проверка contacts_id
            cid = d.get('contacts_id')
            if cid:
                cid_str = str(cid)
                # Телефон содержит + или очень длинное число с точками
                if '+' in cid_str or ('.' in cid_str and len(cid_str) > 10):
                    if not problems_found:
                        print("❌ НАЙДЕНЫ ПРОБЛЕМЫ:")
                        problems_found = True
                    print(f"  contacts_id содержит телефон: event_id={d.get('event_id')}, contacts_id={cid_str}")
            
            # Проверка contacts_phones
            phones = d.get('contacts_phones')
            if phones:
                phones_str = str(phones)
                # Флаг - это один символ или булево значение
                if phones_str in ['✓', 'True', 'true', '1', '0'] or (phones_str.isdigit() and len(phones_str) == 1):
                    if not problems_found:
                        print("❌ НАЙДЕНЫ ПРОБЛЕМЫ:")
                        problems_found = True
                    print(f"  contacts_phones содержит флаг: event_id={d.get('event_id')}, contacts_phones={phones_str}")
        
        if not problems_found:
            print("✅ В последних 200 записях проблем не найдено!")
            print("   Все данные правильные:")
            print("   - lead_responsible_user_group: названия групп")
            print("   - contacts_id: ID контактов (числа)")
            print("   - contacts_phones: телефоны (строки)")
        
    finally:
        db.close()

if __name__ == "__main__":
    main()

