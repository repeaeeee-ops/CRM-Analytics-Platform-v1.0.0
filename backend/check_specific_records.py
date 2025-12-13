"""
Проверка конкретных записей, которые видит пользователь
"""
import sys
import io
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
        print("ПРОВЕРКА КОНКРЕТНЫХ ЗАПИСЕЙ (которые видит пользователь)")
        print("=" * 120)
        print()
        
        # Проверяем записи с конкретными значениями, которые видит пользователь
        print("1. Записи где lead_responsible_user_group содержит ID (39708843, 39731037):")
        print("-" * 120)
        
        # Ищем записи, где group содержит эти ID
        events_with_id_in_group = db.query(AmoEvent).filter(
            AmoEvent.lead_responsible_user_group.in_(['39708843', '39731037'])
        ).limit(10).all()
        
        if events_with_id_in_group:
            print(f"   Найдено {len(events_with_id_in_group)} записей с ID в lead_responsible_user_group")
            for e in events_with_id_in_group[:5]:
                print(f"   ID={e.id}, lead_id={e.lead_id}, group={e.lead_responsible_user_group}, contacts_id={e.contacts_id}, contacts_phones={e.contacts_phones}")
        else:
            print("   ✅ Записей с ID в lead_responsible_user_group не найдено")
        
        print()
        print("2. Записи где contacts_id содержит телефоны (+66634077420, +393331639626):")
        print("-" * 120)
        
        # Проверяем, есть ли записи где contacts_id - это Integer, но значение похоже на телефон
        # Но contacts_id это Integer поле, так что телефоны там быть не могут
        # Возможно, проблема в том, что данные перепутаны при отображении
        
        # Проверяем записи с этими lead_id
        events_by_lead = db.query(AmoEvent).filter(
            AmoEvent.lead_id.in_([39236259, 39262623])  # lead_id из примеров
        ).limit(10).all()
        
        print(f"   Проверяем записи с lead_id 39236259, 39262623:")
        for e in events_by_lead:
            d = e.to_dict()
            print(f"   event_id={e.id}, lead_id={e.lead_id}")
            print(f"     lead_responsible_user_group: {d.get('lead_responsible_user_group')} (type: {type(d.get('lead_responsible_user_group')).__name__})")
            print(f"     contacts_id: {d.get('contacts_id')} (type: {type(d.get('contacts_id')).__name__})")
            print(f"     contacts_phones: {d.get('contacts_phones')} (type: {type(d.get('contacts_phones')).__name__})")
            print()
        
        print()
        print("3. Проверка последних 200 записей (как в API):")
        print("-" * 120)
        
        events = db.query(AmoEvent).order_by(
            nullslast(desc(AmoEvent.lead_updated_at)),
            nullslast(desc(AmoEvent.event_created_at)),
            desc(AmoEvent.date_created)
        ).limit(200).all()
        
        # Проверяем, есть ли проблемы в этих 200
        problems = {
            'group_id': [],
            'contacts_id_phone': [],
            'phones_flag': []
        }
        
        for e in events:
            d = e.to_dict()
            group = d.get('lead_responsible_user_group')
            cid = d.get('contacts_id')
            phones = d.get('contacts_phones')
            
            # Проверка group
            if group and (str(group).isdigit() or (str(group).startswith('397') and len(str(group)) >= 8)):
                problems['group_id'].append((e.id, e.lead_id, group))
            
            # Проверка contacts_id
            if cid:
                cid_str = str(cid)
                if '+' in cid_str or ('.' in cid_str and len(cid_str) > 10):
                    problems['contacts_id_phone'].append((e.id, e.lead_id, cid))
            
            # Проверка contacts_phones
            if phones and str(phones) in ['✓', 'True', 'true', '1', '0']:
                problems['phones_flag'].append((e.id, e.lead_id, phones))
        
        print(f"   Проблем в последних 200:")
        print(f"     - lead_responsible_user_group с ID: {len(problems['group_id'])}")
        print(f"     - contacts_id с телефонами: {len(problems['contacts_id_phone'])}")
        print(f"     - contacts_phones с флагами: {len(problems['phones_flag'])}")
        
        if any(problems.values()):
            print("   ⚠️  НАЙДЕНЫ ПРОБЛЕМЫ!")
            if problems['group_id']:
                print("   Примеры lead_responsible_user_group с ID:")
                for eid, lid, group in problems['group_id'][:3]:
                    print(f"     event_id={eid}, lead_id={lid}, group={group}")
        else:
            print("   ✅ Проблем не найдено в последних 200")
        
    finally:
        db.close()

if __name__ == "__main__":
    main()

