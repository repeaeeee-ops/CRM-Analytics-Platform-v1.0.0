"""Проверка завершенности синхронизации - сравнение AmoCRM и базы данных"""
import sys
import asyncio
from pathlib import Path
from datetime import datetime, timedelta

# Fix Windows console encoding
if sys.platform == 'win32':
    import io
    sys.stdout = io.TextIOWrapper(sys.stdout.buffer, encoding='utf-8', errors='replace')
    sys.stderr = io.TextIOWrapper(sys.stderr.buffer, encoding='utf-8', errors='replace')

# Add backend to path
backend_path = Path(__file__).parent
sys.path.insert(0, str(backend_path))

from app.database import SessionLocal, init_db
from app.services.amo_auth_service import AmoAuthService
from app.services.amo_service import AmoService
from app.services.sync_utils import RateLimiter
from sqlalchemy import func, text
from app.models.amo_event import AmoEvent


async def check_amocrm_total_leads(start_date: datetime, end_date: datetime) -> int:
    """Получить общее количество лидов из AmoCRM за период"""
    print("\n[AMOCRM] Подключение к AmoCRM API...")
    
    auth_service = AmoAuthService()
    rate_limiter = RateLimiter(rps=50.0)
    amo_service = AmoService(auth_service, rate_limiter=rate_limiter, concurrency=25)
    
    try:
        # Используем get_deals_in_date_range для получения всех лидов за период
        print(f"[AMOCRM] Запрос лидов за период: {start_date.date()} - {end_date.date()}")
        leads = await amo_service.get_deals_in_date_range(start_date, end_date)
        total_leads = len(leads)
        print(f"[AMOCRM] Всего лидов в AmoCRM за период: {total_leads}")
        
        # Получаем уникальные ID лидов (на случай дублей)
        unique_lead_ids = set(lead.get('id') for lead in leads if lead.get('id'))
        unique_count = len(unique_lead_ids)
        print(f"[AMOCRM] Уникальных лидов: {unique_count}")
        
        return unique_count
        
    except Exception as e:
        print(f"[AMOCRM] Ошибка при получении данных: {e}")
        import traceback
        traceback.print_exc()
        return 0
    finally:
        await amo_service.close()


def check_database_status() -> dict:
    """Проверить состояние базы данных"""
    print("\n[DATABASE] Проверка базы данных...")
    
    db = SessionLocal()
    try:
        # Инициализация БД
        init_db()
        
        # Подсчет событий и лидов
        total_events = db.query(func.count(AmoEvent.id)).scalar()
        total_leads = db.query(func.count(func.distinct(AmoEvent.lead_id))).filter(
            AmoEvent.lead_id.isnot(None)
        ).scalar()
        
        # Получение диапазона дат
        result = db.execute(text("""
            SELECT 
                MIN(date_created) as min_date,
                MAX(date_created) as max_date,
                MIN(lead_created_at) as min_lead_created,
                MAX(lead_created_at) as max_lead_created
            FROM amo_events
        """))
        row = result.fetchone()
        
        min_date = row[0] if row and row[0] else None
        max_date = row[1] if row and row[1] else None
        min_lead_created = row[2] if row and row[2] else None
        max_lead_created = row[3] if row and row[3] else None
        
        print(f"[DATABASE] Всего событий: {total_events}")
        print(f"[DATABASE] Уникальных лидов: {total_leads}")
        if min_date and max_date:
            print(f"[DATABASE] Диапазон дат событий: {min_date} - {max_date}")
        if min_lead_created and max_lead_created:
            min_lead_dt = datetime.fromtimestamp(min_lead_created) if min_lead_created else None
            max_lead_dt = datetime.fromtimestamp(max_lead_created) if max_lead_created else None
            if min_lead_dt and max_lead_dt:
                print(f"[DATABASE] Диапазон создания лидов: {min_lead_dt.date()} - {max_lead_dt.date()}")
        
        return {
            'total_events': total_events,
            'total_leads': total_leads,
            'min_date': min_date,
            'max_date': max_date,
            'min_lead_created': min_lead_created,
            'max_lead_created': max_lead_created
        }
    except Exception as e:
        print(f"[DATABASE] Ошибка: {e}")
        import traceback
        traceback.print_exc()
        return {}
    finally:
        db.close()


async def main():
    """Основная функция проверки"""
    print("=" * 80)
    print("ПРОВЕРКА ЗАВЕРШЕННОСТИ СИНХРОНИЗАЦИИ")
    print("=" * 80)
    
    # Период синхронизации (как в full_sync_with_metrics.py)
    end_date = (datetime.now() + timedelta(days=30)).replace(hour=23, minute=59, second=59)
    start_date = (datetime.now() - timedelta(days=365)).replace(hour=0, minute=0, second=0)
    
    print(f"\nПериод проверки: {start_date.date()} - {end_date.date()}")
    print(f"(Соответствует периоду синхронизации)")
    
    # 1. Проверка базы данных
    db_status = check_database_status()
    
    if not db_status:
        print("\n[ERROR] Не удалось получить статус базы данных")
        return
    
    # 2. Проверка AmoCRM
    amocrm_total = await check_amocrm_total_leads(start_date, end_date)
    
    # 3. Сравнение
    print("\n" + "=" * 80)
    print("СРАВНЕНИЕ ДАННЫХ")
    print("=" * 80)
    
    db_leads = db_status.get('total_leads', 0)
    
    print(f"\nAmoCRM (за период {start_date.date()} - {end_date.date()}):")
    print(f"  Лидов получено: {amocrm_total}")
    if amocrm_total >= 10000:
        print(f"  ⚠️  ВНИМАНИЕ: Получено максимум 10,000 лидов из-за ограничения пагинации (40 страниц)")
        print(f"  ⚠️  В AmoCRM может быть больше лидов за этот период!")
    
    print(f"\nБаза данных:")
    print(f"  Лидов: {db_leads}")
    
    print(f"\nРезультат:")
    if amocrm_total > 0:
        # Если в БД больше лидов, чем получено из API, значит синхронизация охватывает больший период
        if db_leads > amocrm_total:
            print(f"  ✅ В базе данных БОЛЬШЕ лидов ({db_leads}), чем получено из API за период ({amocrm_total})")
            print(f"  Это означает, что:")
            print(f"    - Синхронизация была выполнена за БОЛЬШИЙ период, чем проверяемый")
            print(f"    - ИЛИ в AmoCRM больше лидов, чем удалось получить из-за ограничений API")
            print(f"  Статус: ✅ СИНХРОНИЗАЦИЯ ВЫПОЛНЕНА (в БД больше данных)")
        else:
            percentage = (db_leads / amocrm_total) * 100 if amocrm_total > 0 else 0
            print(f"  Выгружено: {db_leads} из {amocrm_total} ({percentage:.1f}%)")
            
            if db_leads >= amocrm_total * 0.95:  # 95% - считаем завершенной
                print(f"  Статус: ✅ СИНХРОНИЗАЦИЯ ЗАВЕРШЕНА (выгружено >= 95%)")
            elif db_leads >= amocrm_total * 0.80:
                print(f"  Статус: ⚠️  СИНХРОНИЗАЦИЯ ПОЧТИ ЗАВЕРШЕНА ({percentage:.1f}%)")
                missing = amocrm_total - db_leads
                print(f"  Не хватает: ~{missing} лидов")
            else:
                print(f"  Статус: ❌ СИНХРОНИЗАЦИЯ НЕ ЗАВЕРШЕНА ({percentage:.1f}%)")
                missing = amocrm_total - db_leads
                print(f"  Не хватает: ~{missing} лидов")
    else:
        print(f"  ⚠️  Не удалось получить данные из AmoCRM")
    
    # Проверка последней даты
    if db_status.get('max_date'):
        last_sync_date = db_status['max_date']
        print(f"\nПоследнее обновление в БД: {last_sync_date}")
        
        # Handle different date types
        try:
            if isinstance(last_sync_date, str):
                from dateutil import parser
                last_sync_date_naive = parser.parse(last_sync_date)
                if last_sync_date_naive.tzinfo:
                    last_sync_date_naive = last_sync_date_naive.replace(tzinfo=None)
            elif hasattr(last_sync_date, 'tzinfo') and last_sync_date.tzinfo is not None:
                last_sync_date_naive = last_sync_date.replace(tzinfo=None)
            else:
                last_sync_date_naive = last_sync_date
            
            days_ago = (datetime.now() - last_sync_date_naive).days
            print(f"Дней назад: {days_ago}")
            if days_ago <= 1:
                print("  ✅ Синхронизация недавно обновлялась")
            elif days_ago <= 7:
                print("  ⚠️  Синхронизация обновлялась недавно, но может быть не завершена")
            else:
                print("  ❌ Синхронизация давно не обновлялась")
        except Exception as e:
            print(f"  ⚠️  Не удалось вычислить время с последнего обновления: {e}")
    
    print("\n" + "=" * 80)


if __name__ == "__main__":
    asyncio.run(main())

