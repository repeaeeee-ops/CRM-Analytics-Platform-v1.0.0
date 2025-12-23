"""
Скрипт для проверки реального объёма данных в amoCRM
Определяет:
- Общее количество лидов
- Общее количество событий (notes)
- Самую раннюю дату события
- Покрытие по времени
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
from loguru import logger

async def check_amocrm_data_volume():
    """Проверка объёма данных в amoCRM"""
    print("="*80)
    print("ПРОВЕРКА ОБЪЁМА ДАННЫХ В AMOCRM")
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
        
        # 1. Получить ВСЕ лиды (без фильтров)
        print("\n1️⃣  Получение всех лидов из amoCRM...")
        all_leads = []
        page = 1
        max_pages = 2000  # Увеличенный лимит для полной проверки
        
        while page <= max_pages:
            leads = await amo_service.get_leads(filters=None, limit=250, page=page)
            
            if not leads or len(leads) == 0:
                print(f"   Страница {page}: лидов нет, завершение")
                break
            
            all_leads.extend(leads)
            print(f"   Страница {page}: +{len(leads)} лидов (всего: {len(all_leads)})")
            
            if len(leads) < 250:
                print(f"   Последняя страница (получено {len(leads)} < 250)")
                break
            
            page += 1
            
            # Защита от бесконечного цикла
            if page > max_pages:
                print(f"   ⚠️  Достигнут лимит страниц ({max_pages}), возможно есть ещё данные")
                break
        
        total_leads = len(all_leads)
        print(f"\n✅ Всего лидов в amoCRM: {total_leads}")
        
        # 2. Найти самую раннюю и самую позднюю дату
        print("\n2️⃣  Анализ дат лидов...")
        earliest_date = None
        latest_date = None
        dates_with_updated = []
        dates_with_created = []
        
        for lead in all_leads:
            updated_at = lead.get('updated_at')
            created_at = lead.get('created_at')
            
            if updated_at:
                date_updated = datetime.fromtimestamp(updated_at, tz=ZoneInfo('UTC'))
                dates_with_updated.append(date_updated)
                if earliest_date is None or date_updated < earliest_date:
                    earliest_date = date_updated
                if latest_date is None or date_updated > latest_date:
                    latest_date = date_updated
            
            if created_at:
                date_created = datetime.fromtimestamp(created_at, tz=ZoneInfo('UTC'))
                dates_with_created.append(date_created)
        
        if earliest_date:
            print(f"   Самая ранняя дата (updated_at): {earliest_date.strftime('%Y-%m-%d %H:%M:%S')} UTC")
        if latest_date:
            print(f"   Самая поздняя дата (updated_at): {latest_date.strftime('%Y-%m-%d %H:%M:%S')} UTC")
        if dates_with_created:
            earliest_created = min(dates_with_created)
            print(f"   Самая ранняя дата (created_at): {earliest_created.strftime('%Y-%m-%d %H:%M:%S')} UTC")
        
        # 3. Подсчитать события (notes) для выборки лидов
        print("\n3️⃣  Подсчёт событий (notes) для выборки лидов...")
        print("   (Проверяем первые 100 лидов для оценки общего количества)")
        
        sample_size = min(100, total_leads)
        total_events_sample = 0
        events_by_lead = {}
        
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
            events_by_lead[lead_id] = events_count
            total_events_sample += events_count
            
            if (i + 1) % 10 == 0:
                print(f"   Проверено {i + 1}/{sample_size} лидов, событий: {total_events_sample}")
        
        # Экстраполируем на все лиды
        if sample_size > 0:
            avg_events_per_lead = total_events_sample / sample_size
            estimated_total_events = int(avg_events_per_lead * total_leads)
            print(f"\n   Среднее событий на лид: {avg_events_per_lead:.2f}")
            print(f"   Оценочное общее количество событий: ~{estimated_total_events:,}")
        else:
            estimated_total_events = 0
        
        # 4. Найти самую раннюю дату события
        print("\n4️⃣  Поиск самой ранней даты события...")
        earliest_event_date = None
        
        # Проверяем первые 50 лидов для поиска самой ранней даты
        check_size = min(50, total_leads)
        for i, lead in enumerate(all_leads[:check_size]):
            lead_id = lead.get('id')
            if not lead_id:
                continue
            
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
                                if earliest_event_date is None or note_date < earliest_event_date:
                                    earliest_event_date = note_date
            
            # Также проверяем дату обновления лида
            lead_updated = lead.get('updated_at')
            if lead_updated:
                lead_date = datetime.fromtimestamp(lead_updated, tz=ZoneInfo('UTC'))
                if earliest_event_date is None or lead_date < earliest_event_date:
                    earliest_event_date = lead_date
        
        if earliest_event_date:
            print(f"   Самая ранняя дата события (из выборки): {earliest_event_date.strftime('%Y-%m-%d %H:%M:%S')} UTC")
        else:
            print("   ⚠️  Не удалось определить самую раннюю дату события")
        
        # 5. Финальный отчёт
        print("\n" + "="*80)
        print("ИТОГОВЫЙ ОТЧЁТ")
        print("="*80)
        print()
        print(f"📊 ЛИДЫ:")
        print(f"   Всего лидов в amoCRM: {total_leads:,}")
        print(f"   Диапазон дат (updated_at): {earliest_date.strftime('%Y-%m-%d') if earliest_date else 'N/A'} → {latest_date.strftime('%Y-%m-%d') if latest_date else 'N/A'}")
        print()
        print(f"📊 СОБЫТИЯ:")
        print(f"   Оценочное количество событий: ~{estimated_total_events:,}")
        print(f"   Самая ранняя дата события: {earliest_event_date.strftime('%Y-%m-%d %H:%M:%S') if earliest_event_date else 'N/A'} UTC")
        print()
        print(f"📊 API ENDPOINTS:")
        print(f"   Используется: GET /api/v4/leads (без фильтров)")
        print(f"   Лимит на страницу: 250 лидов")
        print(f"   Всего страниц получено: {page - 1}")
        print()
        print(f"📊 ОГРАНИЧЕНИЯ:")
        print(f"   - AmoCRM API возвращает максимум 250 лидов на страницу")
        print(f"   - Фильтры по дате работают через filter[updated_at][from] и filter[updated_at][to]")
        print(f"   - События получаются через GET /api/v4/leads/{'{lead_id}'}/notes")
        print()
        
        # Сохранить результаты в файл
        report_file = backend_path / "amocrm_data_volume_report.txt"
        with open(report_file, 'w', encoding='utf-8') as f:
            f.write("ОТЧЁТ ОБ ОБЪЁМЕ ДАННЫХ В AMOCRM\n")
            f.write("="*80 + "\n\n")
            f.write(f"Дата проверки: {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}\n\n")
            f.write(f"ЛИДЫ:\n")
            f.write(f"  Всего лидов: {total_leads:,}\n")
            f.write(f"  Самая ранняя дата (updated_at): {earliest_date.strftime('%Y-%m-%d %H:%M:%S') if earliest_date else 'N/A'} UTC\n")
            f.write(f"  Самая поздняя дата (updated_at): {latest_date.strftime('%Y-%m-%d %H:%M:%S') if latest_date else 'N/A'} UTC\n\n")
            f.write(f"СОБЫТИЯ:\n")
            f.write(f"  Оценочное количество: ~{estimated_total_events:,}\n")
            f.write(f"  Самая ранняя дата события: {earliest_event_date.strftime('%Y-%m-%d %H:%M:%S') if earliest_event_date else 'N/A'} UTC\n\n")
            f.write(f"API:\n")
            f.write(f"  Endpoint: GET /api/v4/leads\n")
            f.write(f"  Страниц получено: {page - 1}\n")
            f.write(f"  Лимит на страницу: 250\n")
        
        print(f"✅ Отчёт сохранён в: {report_file}")
        
        return {
            'total_leads': total_leads,
            'estimated_total_events': estimated_total_events,
            'earliest_date': earliest_date.isoformat() if earliest_date else None,
            'latest_date': latest_date.isoformat() if latest_date else None,
            'earliest_event_date': earliest_event_date.isoformat() if earliest_event_date else None,
            'pages_fetched': page - 1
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
    result = asyncio.run(check_amocrm_data_volume())
    if result:
        print("\n✅ Проверка завершена успешно!")
    else:
        print("\n❌ Проверка завершилась с ошибкой")

