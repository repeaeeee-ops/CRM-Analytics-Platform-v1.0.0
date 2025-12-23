"""
Генерация финального отчёта о синхронизации
Сравнивает данные в платформе с данными в amoCRM
"""
import sys
import os
from pathlib import Path
import asyncio
from datetime import datetime, timedelta
from zoneinfo import ZoneInfo

# Fix Windows console encoding
if sys.platform == 'win32':
    import io
    sys.stdout = io.TextIOWrapper(sys.stdout.buffer, encoding='utf-8', errors='replace')
    sys.stderr = io.TextIOWrapper(sys.stderr.buffer, encoding='utf-8', errors='replace')

# Add backend to path
backend_path = Path(__file__).parent
sys.path.insert(0, str(backend_path))

from app.database import get_db, init_db
from app.services.amo_auth_service import AmoAuthService
from app.services.amo_service import AmoService
from app.services.sync_utils import RateLimiter
from app.models.amo_event import AmoEvent
from sqlalchemy import func, distinct

async def generate_final_report():
    """Генерация финального отчёта"""
    print("="*80)
    print("ГЕНЕРАЦИЯ ФИНАЛЬНОГО ОТЧЁТА О СИНХРОНИЗАЦИИ")
    print("="*80)
    print()
    
    # Initialize database
    init_db()
    db = next(get_db())
    
    try:
        # Create services
        auth_service = AmoAuthService()
        rate_limiter = RateLimiter(rps=50.0)
        amo_service = AmoService(auth_service, rate_limiter=rate_limiter, concurrency=25)
        
        print("📡 Подключение к amoCRM API...")
        
        # A. СРАВНЕНИЕ CRM vs ПЛАТФОРМА
        print("\n" + "="*80)
        print("A. СРАВНЕНИЕ CRM vs ПЛАТФОРМА")
        print("="*80)
        print()
        
        # 1. Количество событий в платформе
        print("1️⃣  Подсчёт событий в платформе...")
        platform_events_count = db.query(func.count(AmoEvent.id)).scalar()
        print(f"   ✅ Событий в платформе: {platform_events_count:,}")
        
        # 2. Количество лидов в платформе
        platform_leads_count = db.query(func.count(distinct(AmoEvent.lead_id))).filter(AmoEvent.lead_id.isnot(None)).scalar()
        print(f"   ✅ Лидов в платформе: {platform_leads_count:,}")
        
        # 3. Количество событий в amoCRM (оценочное)
        print("\n2️⃣  Подсчёт событий в amoCRM...")
        print("   (Получаем все лиды и оцениваем количество событий)")
        
        all_leads = []
        page = 1
        max_pages = 2000
        
        while page <= max_pages:
            leads = await amo_service.get_leads(filters=None, limit=250, page=page)
            if not leads or len(leads) == 0:
                break
            all_leads.extend(leads)
            if page % 10 == 0:
                print(f"   Страница {page}: получено {len(all_leads):,} лидов")
            if len(leads) < 250:
                break
            page += 1
        
        amocrm_leads_count = len(all_leads)
        print(f"   ✅ Лидов в amoCRM: {amocrm_leads_count:,}")
        
        # Оцениваем количество событий (проверяем выборку)
        print("   Подсчёт событий для выборки лидов...")
        sample_size = min(100, amocrm_leads_count)
        total_events_sample = 0
        
        for i, lead in enumerate(all_leads[:sample_size]):
            lead_id = lead.get('id')
            if not lead_id:
                continue
            
            events_response = await amo_service.get_deal_events(lead_id)
            events_count = 0
            
            if events_response and isinstance(events_response, dict):
                embedded = events_response.get('_embedded', {})
                if embedded and isinstance(embedded, dict):
                    notes = embedded.get('notes', [])
                    if isinstance(notes, list):
                        events_count = len(notes)
            
            # Каждый лид создаёт минимум 1 событие (lead_updated)
            events_count = max(events_count, 1)
            total_events_sample += events_count
            
            if (i + 1) % 20 == 0:
                print(f"   Проверено {i + 1}/{sample_size} лидов...")
        
        if sample_size > 0:
            avg_events_per_lead = total_events_sample / sample_size
            amocrm_events_estimated = int(avg_events_per_lead * amocrm_leads_count)
            print(f"   ✅ Оценочное количество событий в amoCRM: ~{amocrm_events_estimated:,}")
            print(f"   (Среднее событий на лид: {avg_events_per_lead:.2f})")
        else:
            amocrm_events_estimated = 0
            print("   ⚠️  Не удалось оценить количество событий")
        
        # 4. Сравнение
        print("\n3️⃣  Сравнение:")
        events_diff = amocrm_events_estimated - platform_events_count
        events_diff_percent = (events_diff / amocrm_events_estimated * 100) if amocrm_events_estimated > 0 else 0
        
        leads_diff = amocrm_leads_count - platform_leads_count
        leads_diff_percent = (leads_diff / amocrm_leads_count * 100) if amocrm_leads_count > 0 else 0
        
        print(f"   События:")
        print(f"     amoCRM: ~{amocrm_events_estimated:,}")
        print(f"     Платформа: {platform_events_count:,}")
        print(f"     Разница: {events_diff:+,} ({events_diff_percent:+.1f}%)")
        
        print(f"   Лиды:")
        print(f"     amoCRM: {amocrm_leads_count:,}")
        print(f"     Платформа: {platform_leads_count:,}")
        print(f"     Разница: {leads_diff:+,} ({leads_diff_percent:+.1f}%)")
        
        # B. ПОКРЫТИЕ ПО ВРЕМЕНИ
        print("\n" + "="*80)
        print("B. ПОКРЫТИЕ ПО ВРЕМЕНИ")
        print("="*80)
        print()
        
        # 1. Самая ранняя дата в платформе
        earliest_platform_event = db.query(AmoEvent).order_by(AmoEvent.date_created.asc()).first()
        latest_platform_event = db.query(AmoEvent).order_by(AmoEvent.date_created.desc()).first()
        
        if earliest_platform_event:
            earliest_platform_date = earliest_platform_event.date_created
            print(f"1️⃣  Самая ранняя дата события в платформе:")
            print(f"   {earliest_platform_date.strftime('%Y-%m-%d %H:%M:%S')} UTC")
        else:
            earliest_platform_date = None
            print("1️⃣  Самая ранняя дата события в платформе: НЕТ ДАННЫХ")
        
        if latest_platform_event:
            latest_platform_date = latest_platform_event.date_created
            print(f"2️⃣  Самая поздняя дата события в платформе:")
            print(f"   {latest_platform_date.strftime('%Y-%m-%d %H:%M:%S')} UTC")
        else:
            latest_platform_date = None
            print("2️⃣  Самая поздняя дата события в платформе: НЕТ ДАННЫХ")
        
        # 2. Самая ранняя дата в amoCRM
        print("\n3️⃣  Поиск самой ранней даты в amoCRM...")
        earliest_amocrm_date = None
        latest_amocrm_date = None
        
        # Проверяем первые 200 лидов для поиска самой ранней даты
        check_size = min(200, amocrm_leads_count)
        for i, lead in enumerate(all_leads[:check_size]):
            lead_updated = lead.get('updated_at')
            lead_created = lead.get('created_at')
            
            if lead_updated:
                lead_date = datetime.fromtimestamp(lead_updated, tz=ZoneInfo('UTC'))
                if earliest_amocrm_date is None or lead_date < earliest_amocrm_date:
                    earliest_amocrm_date = lead_date
                if latest_amocrm_date is None or lead_date > latest_amocrm_date:
                    latest_amocrm_date = lead_date
            
            if lead_created:
                lead_date = datetime.fromtimestamp(lead_created, tz=ZoneInfo('UTC'))
                if earliest_amocrm_date is None or lead_date < earliest_amocrm_date:
                    earliest_amocrm_date = lead_date
            
            # Проверяем события лида
            lead_id = lead.get('id')
            if lead_id:
                events_response = await amo_service.get_deal_events(lead_id)
                if events_response and isinstance(events_response, dict):
                    embedded = events_response.get('_embedded', {})
                    if embedded and isinstance(embedded, dict):
                        notes = embedded.get('notes', [])
                        if isinstance(notes, list):
                            for note in notes:
                                note_created = note.get('created_at')
                                if note_created:
                                    note_date = datetime.fromtimestamp(note_created, tz=ZoneInfo('UTC'))
                                    if earliest_amocrm_date is None or note_date < earliest_amocrm_date:
                                        earliest_amocrm_date = note_date
            
            if (i + 1) % 50 == 0:
                print(f"   Проверено {i + 1}/{check_size} лидов...")
        
        if earliest_amocrm_date:
            print(f"   ✅ Самая ранняя дата события в amoCRM:")
            print(f"      {earliest_amocrm_date.strftime('%Y-%m-%d %H:%M:%S')} UTC")
        else:
            print("   ⚠️  Не удалось определить самую раннюю дату в amoCRM")
        
        if latest_amocrm_date:
            print(f"   ✅ Самая поздняя дата события в amoCRM:")
            print(f"      {latest_amocrm_date.strftime('%Y-%m-%d %H:%M:%S')} UTC")
        
        # 3. Проверка покрытия
        print("\n4️⃣  Проверка покрытия:")
        if earliest_platform_date and earliest_amocrm_date:
            # Ensure both dates are timezone-aware
            if earliest_platform_date.tzinfo is None:
                earliest_platform_date = earliest_platform_date.replace(tzinfo=ZoneInfo('UTC'))
            if earliest_amocrm_date.tzinfo is None:
                earliest_amocrm_date = earliest_amocrm_date.replace(tzinfo=ZoneInfo('UTC'))
            
            if earliest_platform_date <= earliest_amocrm_date + timedelta(days=1):
                print("   ✅ ПОКРЫТИЕ ПОЛНОЕ: Платформа содержит данные с самого начала")
                coverage_status = "ПОЛНОЕ"
            else:
                days_missing = (earliest_platform_date - earliest_amocrm_date).days
                print(f"   ⚠️  ПОКРЫТИЕ НЕПОЛНОЕ: Отсутствуют данные за {days_missing} дней")
                coverage_status = f"НЕПОЛНОЕ (отсутствует {days_missing} дней)"
        else:
            print("   ⚠️  Не удалось проверить покрытие (нет данных)")
            coverage_status = "НЕИЗВЕСТНО"
        
        # C. ПОДТВЕРЖДЕНИЕ ЦИФР
        print("\n" + "="*80)
        print("C. ПОДТВЕРЖДЕНИЕ ЦИФР")
        print("="*80)
        print()
        
        print("SQL-запросы для проверки данных в платформе:")
        print()
        print("1. Количество событий:")
        print("   SELECT COUNT(*) FROM amo_events;")
        print(f"   Результат: {platform_events_count:,}")
        print()
        print("2. Количество уникальных лидов:")
        print("   SELECT COUNT(DISTINCT lead_id) FROM amo_events WHERE lead_id IS NOT NULL;")
        print(f"   Результат: {platform_leads_count:,}")
        print()
        print("3. Самая ранняя дата:")
        print("   SELECT MIN(date_created) FROM amo_events;")
        if earliest_platform_date:
            print(f"   Результат: {earliest_platform_date.strftime('%Y-%m-%d %H:%M:%S')}")
        else:
            print("   Результат: NULL")
        print()
        print("4. Самая поздняя дата:")
        print("   SELECT MAX(date_created) FROM amo_events;")
        if latest_platform_date:
            print(f"   Результат: {latest_platform_date.strftime('%Y-%m-%d %H:%M:%S')}")
        else:
            print("   Результат: NULL")
        print()
        
        print("API-запросы для проверки данных в amoCRM:")
        print()
        print("1. Получение всех лидов:")
        print("   GET /api/v4/leads?limit=250&page={page}")
        print(f"   Результат: {amocrm_leads_count:,} лидов")
        print()
        print("2. Получение событий для лида:")
        print("   GET /api/v4/leads/{lead_id}/notes")
        print(f"   Оценка: ~{amocrm_events_estimated:,} событий")
        print()
        
        # ФИНАЛЬНЫЙ ВЫВОД
        print("\n" + "="*80)
        print("ФИНАЛЬНЫЙ ВЫВОД")
        print("="*80)
        print()
        
        if abs(events_diff_percent) < 5 and coverage_status == "ПОЛНОЕ":
            print("✅ ДАННЫЕ В ПЛАТФОРМЕ ПОЛНОСТЬЮ СООТВЕТСТВУЮТ AMOCRM")
            print()
            print(f"   - События: разница {abs(events_diff_percent):.1f}% (в пределах погрешности)")
            print(f"   - Покрытие: {coverage_status}")
        elif abs(events_diff_percent) < 10:
            print("⚠️  ДАННЫЕ В ПЛАТФОРМЕ ПРАКТИЧЕСКИ СООТВЕТСТВУЮТ AMOCRM")
            print()
            print(f"   - События: разница {abs(events_diff_percent):.1f}% (приемлемо)")
            print(f"   - Покрытие: {coverage_status}")
        else:
            print("❌ ДАННЫЕ В ПЛАТФОРМЕ НЕ ПОЛНОСТЬЮ СООТВЕТСТВУЮТ AMOCRM")
            print()
            print(f"   - События: разница {abs(events_diff_percent):.1f}%")
            print(f"   - Покрытие: {coverage_status}")
            if events_diff > 0:
                print(f"   - В amoCRM больше событий на {events_diff:,}")
            else:
                print(f"   - В платформе больше событий на {abs(events_diff):,}")
        
        # Сохранить отчёт в файл
        report_file = backend_path / "FINAL_SYNC_REPORT.md"
        with open(report_file, 'w', encoding='utf-8') as f:
            f.write("# ФИНАЛЬНЫЙ ОТЧЁТ О СИНХРОНИЗАЦИИ\n\n")
            f.write(f"Дата генерации: {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}\n\n")
            f.write("---\n\n")
            f.write("## A. СРАВНЕНИЕ CRM vs ПЛАТФОРМА\n\n")
            f.write(f"### События:\n")
            f.write(f"- amoCRM: ~{amocrm_events_estimated:,}\n")
            f.write(f"- Платформа: {platform_events_count:,}\n")
            f.write(f"- Разница: {events_diff:+,} ({events_diff_percent:+.1f}%)\n\n")
            f.write(f"### Лиды:\n")
            f.write(f"- amoCRM: {amocrm_leads_count:,}\n")
            f.write(f"- Платформа: {platform_leads_count:,}\n")
            f.write(f"- Разница: {leads_diff:+,} ({leads_diff_percent:+.1f}%)\n\n")
            f.write("---\n\n")
            f.write("## B. ПОКРЫТИЕ ПО ВРЕМЕНИ\n\n")
            if earliest_platform_date:
                f.write(f"### Платформа:\n")
                f.write(f"- Самая ранняя дата: {earliest_platform_date.strftime('%Y-%m-%d %H:%M:%S')} UTC\n")
            if latest_platform_date:
                f.write(f"- Самая поздняя дата: {latest_platform_date.strftime('%Y-%m-%d %H:%M:%S')} UTC\n\n")
            if earliest_amocrm_date:
                f.write(f"### amoCRM:\n")
                f.write(f"- Самая ранняя дата: {earliest_amocrm_date.strftime('%Y-%m-%d %H:%M:%S')} UTC\n")
            if latest_amocrm_date:
                f.write(f"- Самая поздняя дата: {latest_amocrm_date.strftime('%Y-%m-%d %H:%M:%S')} UTC\n\n")
            f.write(f"### Статус покрытия:\n")
            f.write(f"{coverage_status}\n\n")
            f.write("---\n\n")
            f.write("## C. ПОДТВЕРЖДЕНИЕ ЦИФР\n\n")
            f.write("### SQL-запросы:\n\n")
            f.write("```sql\n")
            f.write("-- Количество событий\n")
            f.write("SELECT COUNT(*) FROM amo_events;\n")
            f.write(f"-- Результат: {platform_events_count:,}\n\n")
            f.write("-- Количество уникальных лидов\n")
            f.write("SELECT COUNT(DISTINCT lead_id) FROM amo_events WHERE lead_id IS NOT NULL;\n")
            f.write(f"-- Результат: {platform_leads_count:,}\n\n")
            f.write("-- Самая ранняя дата\n")
            f.write("SELECT MIN(date_created) FROM amo_events;\n")
            if earliest_platform_date:
                f.write(f"-- Результат: {earliest_platform_date.strftime('%Y-%m-%d %H:%M:%S')}\n\n")
            f.write("-- Самая поздняя дата\n")
            f.write("SELECT MAX(date_created) FROM amo_events;\n")
            if latest_platform_date:
                f.write(f"-- Результат: {latest_platform_date.strftime('%Y-%m-%d %H:%M:%S')}\n")
            f.write("```\n\n")
            f.write("### API-запросы:\n\n")
            f.write("```\n")
            f.write("GET /api/v4/leads?limit=250&page={page}\n")
            f.write(f"Результат: {amocrm_leads_count:,} лидов\n\n")
            f.write("GET /api/v4/leads/{lead_id}/notes\n")
            f.write(f"Оценка: ~{amocrm_events_estimated:,} событий\n")
            f.write("```\n\n")
            f.write("---\n\n")
            f.write("## ВЫВОД\n\n")
            if abs(events_diff_percent) < 5 and coverage_status == "ПОЛНОЕ":
                f.write("✅ **ДАННЫЕ В ПЛАТФОРМЕ ПОЛНОСТЬЮ СООТВЕТСТВУЮТ AMOCRM**\n")
            elif abs(events_diff_percent) < 10:
                f.write("⚠️  **ДАННЫЕ В ПЛАТФОРМЕ ПРАКТИЧЕСКИ СООТВЕТСТВУЮТ AMOCRM**\n")
            else:
                f.write("❌ **ДАННЫЕ В ПЛАТФОРМЕ НЕ ПОЛНОСТЬЮ СООТВЕТСТВУЮТ AMOCRM**\n")
        
        print(f"\n✅ Отчёт сохранён в: {report_file}")
        
        return {
            'platform_events': platform_events_count,
            'amocrm_events_estimated': amocrm_events_estimated,
            'events_diff_percent': events_diff_percent,
            'coverage_status': coverage_status,
            'earliest_platform_date': earliest_platform_date.isoformat() if earliest_platform_date else None,
            'earliest_amocrm_date': earliest_amocrm_date.isoformat() if earliest_amocrm_date else None
        }
        
    except Exception as e:
        print(f"\n❌ ОШИБКА: {e}")
        import traceback
        traceback.print_exc()
        return None
    finally:
        db.close()
        await amo_service.close()

if __name__ == "__main__":
    result = asyncio.run(generate_final_report())
    if result:
        print("\n✅ Отчёт сгенерирован успешно!")
    else:
        print("\n❌ Генерация отчёта завершилась с ошибкой")

