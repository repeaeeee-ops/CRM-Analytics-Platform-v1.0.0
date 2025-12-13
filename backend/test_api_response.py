"""
Проверка того, что возвращает API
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
        print("ПРОВЕРКА ДАННЫХ, КОТОРЫЕ ВОЗВРАЩАЕТ API")
        print("=" * 120)
        print()
        
        # Симулируем запрос API
        query = db.query(AmoEvent)
        
        # Сортировка как в API
        from sqlalchemy import nullslast
        query = query.order_by(
            nullslast(desc(AmoEvent.lead_updated_at)),
            nullslast(desc(AmoEvent.event_created_at)),
            desc(AmoEvent.date_created)
        )
        
        # Лимит как в API
        events = query.limit(200).all()
        
        print(f"Всего записей в ответе: {len(events)}")
        print()
        print("Первые 5 записей из API response:")
        print("-" * 120)
        
        for idx, event in enumerate(events[:5], 1):
            d = event.to_dict()
            print(f"\nЗапись #{idx} (event_id={d.get('event_id')}):")
            print(f"  lead_id: {d.get('lead_id')}")
            print(f"  lead_responsible_user_group: {d.get('lead_responsible_user_group')} (type: {type(d.get('lead_responsible_user_group')).__name__})")
            print(f"  contacts_id: {d.get('contacts_id')} (type: {type(d.get('contacts_id')).__name__})")
            print(f"  contacts_phones: {d.get('contacts_phones')} (type: {type(d.get('contacts_phones')).__name__})")
            print(f"  lead_source: {d.get('lead_source')}")
        
        print()
        print("=" * 120)
        print("ПРОВЕРКА НА ПРОБЛЕМЫ:")
        print("=" * 120)
        print()
        
        # Проверяем все 200 записей
        problems = {
            'group_with_id': [],
            'contacts_id_with_phone': [],
            'contacts_phones_with_flag': []
        }
        
        for event in events:
            d = event.to_dict()
            
            # Проверка lead_responsible_user_group
            group = d.get('lead_responsible_user_group')
            if group:
                group_str = str(group)
                if group_str.isdigit() or (group_str.startswith('397') and len(group_str) >= 8):
                    problems['group_with_id'].append((d.get('id'), d.get('lead_id'), group_str))
            
            # Проверка contacts_id
            cid = d.get('contacts_id')
            if cid:
                cid_str = str(cid)
                if '+' in cid_str or (cid_str.replace('.', '').replace('-', '').replace(' ', '').isdigit() and len(cid_str.replace('.', '').replace('-', '').replace(' ', '')) > 10):
                    problems['contacts_id_with_phone'].append((d.get('id'), d.get('lead_id'), cid_str))
            
            # Проверка contacts_phones
            phones = d.get('contacts_phones')
            if phones:
                phones_str = str(phones)
                if phones_str in ['✓', 'True', 'true', '1'] or (phones_str.isdigit() and len(phones_str) == 1):
                    problems['contacts_phones_with_flag'].append((d.get('id'), d.get('lead_id'), phones_str))
        
        print(f"Проблемных записей в ответе API:")
        print(f"  - lead_responsible_user_group с ID: {len(problems['group_with_id'])}")
        if problems['group_with_id']:
            print("    Примеры:")
            for eid, lid, group in problems['group_with_id'][:3]:
                print(f"      event_id={eid}, lead_id={lid}, group={group}")
        
        print(f"  - contacts_id с телефонами: {len(problems['contacts_id_with_phone'])}")
        if problems['contacts_id_with_phone']:
            print("    Примеры:")
            for eid, lid, cid in problems['contacts_id_with_phone'][:3]:
                print(f"      event_id={eid}, lead_id={lid}, contacts_id={cid}")
        
        print(f"  - contacts_phones с флагами: {len(problems['contacts_phones_with_flag'])}")
        if problems['contacts_phones_with_flag']:
            print("    Примеры:")
            for eid, lid, phones in problems['contacts_phones_with_flag'][:3]:
                print(f"      event_id={eid}, lead_id={lid}, contacts_phones={phones}")
        
        if not any(problems.values()):
            print("\n✅ В ответе API все данные правильные!")
            print("   Проблема может быть в отображении на фронтенде или в кэше браузера.")
        
    finally:
        db.close()

if __name__ == "__main__":
    main()

