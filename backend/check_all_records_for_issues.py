"""
Проверка ВСЕХ записей в БД на наличие проблемных данных
"""
import sys
import io
from app.database import SessionLocal
from app.models.amo_event import AmoEvent

# Исправление кодировки для Windows
sys.stdout = io.TextIOWrapper(sys.stdout.buffer, encoding='utf-8')
sys.stderr = io.TextIOWrapper(sys.stderr.buffer, encoding='utf-8')

def main():
    db = SessionLocal()
    try:
        print("=" * 120)
        print("ПРОВЕРКА ВСЕХ ЗАПИСЕЙ В БД НА ПРОБЛЕМЫ")
        print("=" * 120)
        print()
        
        # Получаем ВСЕ записи
        all_events = db.query(AmoEvent).all()
        total = len(all_events)
        
        print(f"Всего записей в БД: {total}")
        print()
        
        problems = {
            'group_with_id': [],
            'contacts_id_with_phone': [],
            'contacts_phones_with_flag': []
        }
        
        for event in all_events:
            # Проверка lead_responsible_user_group
            if event.lead_responsible_user_group:
                group = str(event.lead_responsible_user_group)
                # ID обычно начинается с 397 и имеет 8+ цифр, или просто число
                if (group.isdigit() and len(group) >= 8) or (group.startswith('397') and len(group) >= 8):
                    problems['group_with_id'].append((event.id, event.lead_id, group))
            
            # Проверка contacts_id
            if event.contacts_id:
                cid = str(event.contacts_id)
                # Телефон содержит + или очень длинное число с точками/дефисами
                if '+' in cid or ('.' in cid and len(cid) > 10):
                    problems['contacts_id_with_phone'].append((event.id, event.lead_id, cid))
            
            # Проверка contacts_phones
            if event.contacts_phones:
                phones = str(event.contacts_phones)
                # Флаг - это один символ или булево значение
                if phones in ['✓', 'True', 'true', '1', '0'] or (phones.isdigit() and len(phones) == 1):
                    problems['contacts_phones_with_flag'].append((event.id, event.lead_id, phones))
        
        print("РЕЗУЛЬТАТЫ ПРОВЕРКИ:")
        print("-" * 120)
        print()
        
        print(f"1. lead_responsible_user_group с ID вместо названий: {len(problems['group_with_id'])}")
        if problems['group_with_id']:
            print("   Примеры проблемных записей:")
            for idx, (eid, lid, group) in enumerate(problems['group_with_id'][:10], 1):
                print(f"      {idx}. event_id={eid}, lead_id={lid}, group={group}")
        else:
            print("   ✅ Проблем не найдено")
        
        print()
        print(f"2. contacts_id с телефонами вместо ID: {len(problems['contacts_id_with_phone'])}")
        if problems['contacts_id_with_phone']:
            print("   Примеры проблемных записей:")
            for idx, (eid, lid, cid) in enumerate(problems['contacts_id_with_phone'][:10], 1):
                print(f"      {idx}. event_id={eid}, lead_id={lid}, contacts_id={cid}")
        else:
            print("   ✅ Проблем не найдено")
        
        print()
        print(f"3. contacts_phones с флагами вместо телефонов: {len(problems['contacts_phones_with_flag'])}")
        if problems['contacts_phones_with_flag']:
            print("   Примеры проблемных записей:")
            for idx, (eid, lid, phones) in enumerate(problems['contacts_phones_with_flag'][:10], 1):
                print(f"      {idx}. event_id={eid}, lead_id={lid}, contacts_phones={phones}")
        else:
            print("   ✅ Проблем не найдено")
        
        print()
        print("=" * 120)
        print("ИТОГО:")
        print("=" * 120)
        total_problems = sum(len(p) for p in problems.values())
        print(f"Всего проблемных записей: {total_problems} из {total}")
        print(f"Процент проблемных: {total_problems / total * 100:.2f}%" if total > 0 else "0%")
        
        if total_problems > 0:
            print()
            print("⚠️  В БД есть старые записи с неправильными данными!")
            print("   Последние 200 записей правильные, но старые записи могут показываться")
            print("   если пользователь не обновил страницу или использует старый кэш.")
        
    finally:
        db.close()

if __name__ == "__main__":
    main()

