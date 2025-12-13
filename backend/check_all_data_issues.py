"""
Проверка всех записей на наличие неправильных данных
"""
import sys
import io
from app.database import SessionLocal
from app.models.amo_event import AmoEvent
from sqlalchemy import desc, nullslast, or_

# Исправление кодировки для Windows
sys.stdout = io.TextIOWrapper(sys.stdout.buffer, encoding='utf-8')
sys.stderr = io.TextIOWrapper(sys.stderr.buffer, encoding='utf-8')

def main():
    db = SessionLocal()
    try:
        print("=" * 120)
        print("ПРОВЕРКА ВСЕХ ЗАПИСЕЙ НА ПРОБЛЕМЫ")
        print("=" * 120)
        print()
        
        # Проверяем lead_responsible_user_group - ищем записи с ID вместо названий
        print("1. Проверка lead_responsible_user_group (ищем ID вместо названий):")
        print("-" * 120)
        
        all_events = db.query(AmoEvent).filter(
            AmoEvent.lead_responsible_user_group.isnot(None)
        ).limit(100).all()
        
        id_in_group = []
        names_in_group = []
        
        for e in all_events:
            if e.lead_responsible_user_group:
                group = str(e.lead_responsible_user_group)
                # Проверяем, является ли это ID (число или начинается с 397)
                if group.isdigit() or (group.startswith('397') and len(group) >= 8):
                    id_in_group.append((e.id, e.lead_id, group))
                else:
                    names_in_group.append((e.id, e.lead_id, group))
        
        print(f"   Записей с ID в lead_responsible_user_group: {len(id_in_group)}")
        if id_in_group:
            print("   Примеры:")
            for idx, (eid, lid, group) in enumerate(id_in_group[:5]):
                print(f"      ID={eid}, lead_id={lid}, group={group}")
        
        print(f"   Записей с названиями в lead_responsible_user_group: {len(names_in_group)}")
        if names_in_group:
            print("   Примеры:")
            for idx, (eid, lid, group) in enumerate(names_in_group[:5]):
                print(f"      ID={eid}, lead_id={lid}, group={group}")
        
        print()
        
        # Проверяем contacts_id - ищем телефоны вместо ID
        print("2. Проверка contacts_id (ищем телефоны вместо ID):")
        print("-" * 120)
        
        contacts_with_phones = []
        contacts_with_ids = []
        
        for e in all_events:
            if e.contacts_id:
                cid = str(e.contacts_id)
                # Проверяем, является ли это телефоном (содержит + или очень длинное число)
                if '+' in cid or (cid.replace('.', '').replace('-', '').replace(' ', '').isdigit() and len(cid.replace('.', '').replace('-', '').replace(' ', '')) > 10):
                    contacts_with_phones.append((e.id, e.lead_id, cid))
                else:
                    contacts_with_ids.append((e.id, e.lead_id, cid))
        
        print(f"   Записей с телефонами в contacts_id: {len(contacts_with_phones)}")
        if contacts_with_phones:
            print("   Примеры:")
            for idx, (eid, lid, cid) in enumerate(contacts_with_phones[:5]):
                print(f"      ID={eid}, lead_id={lid}, contacts_id={cid}")
        
        print(f"   Записей с ID в contacts_id: {len(contacts_with_ids)}")
        if contacts_with_ids:
            print("   Примеры:")
            for idx, (eid, lid, cid) in enumerate(contacts_with_ids[:5]):
                print(f"      ID={eid}, lead_id={lid}, contacts_id={cid}")
        
        print()
        
        # Проверяем contacts_phones - ищем флаги вместо телефонов
        print("3. Проверка contacts_phones (ищем флаги вместо телефонов):")
        print("-" * 120)
        
        phones_with_flags = []
        phones_with_numbers = []
        
        for e in all_events:
            if e.contacts_phones:
                phones = str(e.contacts_phones)
                # Проверяем, является ли это флагом
                if phones in ['✓', '✓', 'True', 'true', '1', 'True', '1'] or phones.isdigit() and len(phones) == 1:
                    phones_with_flags.append((e.id, e.lead_id, phones))
                elif '+' in phones or any(c.isdigit() for c in phones):
                    phones_with_numbers.append((e.id, e.lead_id, phones))
        
        print(f"   Записей с флагами в contacts_phones: {len(phones_with_flags)}")
        if phones_with_flags:
            print("   Примеры:")
            for idx, (eid, lid, phones) in enumerate(phones_with_flags[:5]):
                print(f"      ID={eid}, lead_id={lid}, contacts_phones={phones}")
        
        print(f"   Записей с телефонами в contacts_phones: {len(phones_with_numbers)}")
        if phones_with_numbers:
            print("   Примеры:")
            for idx, (eid, lid, phones) in enumerate(phones_with_numbers[:5]):
                print(f"      ID={eid}, lead_id={lid}, contacts_phones={phones}")
        
        print()
        print("=" * 120)
        print("ИТОГО:")
        print("=" * 120)
        print(f"Всего проверено записей: {len(all_events)}")
        print(f"Проблемных записей:")
        print(f"  - lead_responsible_user_group с ID: {len(id_in_group)}")
        print(f"  - contacts_id с телефонами: {len(contacts_with_phones)}")
        print(f"  - contacts_phones с флагами: {len(phones_with_flags)}")
        
    finally:
        db.close()

if __name__ == "__main__":
    main()

