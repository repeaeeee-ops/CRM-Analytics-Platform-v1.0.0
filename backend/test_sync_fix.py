"""
Быстрый тест синхронизации для проверки фикса progress_callback
Синхронизирует небольшой период для проверки, что процесс не падает
"""
import sys
import asyncio
from pathlib import Path
from datetime import datetime, timedelta

# Fix Windows console encoding
if sys.platform == 'win32':
    import io
    sys.stdout = io.TextIOWrapper(sys.stdout.buffer, encoding='utf-8', errors='replace')
    sys.stderr = io.TextIOWrapper(sys.stderr.buffer, encoding='utf-8', errors='replace')

backend_path = Path(__file__).parent
sys.path.insert(0, str(backend_path))

from app.database import get_db, init_db
from app.services.amo_auth_service import AmoAuthService
from app.services.amo_service import AmoService
from app.services.amo_events_service import AmoEventsService
from app.services.sync_utils import RateLimiter

async def test_sync():
    """Тестовая синхронизация на небольшой период"""
    print("=" * 80)
    print("ТЕСТОВАЯ СИНХРОНИЗАЦИЯ (ПРОВЕРКА ФИКСА)")
    print("=" * 80)
    print()
    
    init_db()
    db = next(get_db())
    
    try:
        # Создаём сервисы
        auth_service = AmoAuthService()
        rate_limiter = RateLimiter(rps=50.0)
        amo_service = AmoService(auth_service, rate_limiter=rate_limiter, concurrency=25)
        events_service = AmoEventsService(db, amo_service, batch_size=5000, use_queue_writer=True)
        
        # Тестовый период: последние 7 дней
        end_date = datetime.now()
        start_date = end_date - timedelta(days=7)
        
        print(f"Период синхронизации: {start_date.date()} - {end_date.date()}")
        print("(Небольшой период для быстрой проверки)")
        print()
        print("Запуск синхронизации...")
        print("Если progress_callback работает корректно, вы увидите логи прогресса.")
        print()
        
        # Простой progress callback для теста
        callback_called = 0
        def test_progress_callback(data):
            nonlocal callback_called
            callback_called += 1
            processed = data.get('processed_leads', 0)
            events = data.get('saved_events', 0)
            if callback_called % 10 == 1 or processed % 50 == 0:  # Логируем реже для теста
                print(f"  [Progress] Обработано лидов: {processed}, Событий: {events}")
        
        # Запуск синхронизации
        result = await events_service.sync_events_for_period(
            start_date=start_date,
            end_date=end_date,
            sync_name="test_sync_fix",
            reset_checkpoint=False,
            checkpoint_interval=50,
            progress_callback=test_progress_callback
        )
        
        print()
        print("=" * 80)
        print("РЕЗУЛЬТАТ ТЕСТА")
        print("=" * 80)
        print(f"✅ Синхронизация завершена без ошибок!")
        print(f"   Обработано лидов: {result.get('total', 0)}")
        print(f"   Новых событий: {result.get('new', 0)}")
        print(f"   Обновлено событий: {result.get('updated', 0)}")
        print(f"   Ошибок: {result.get('errors', 0)}")
        print(f"   Progress callback вызван: {callback_called} раз")
        print()
        print("✅ ФИКС РАБОТАЕТ: progress_callback не вызывает падение процесса")
        
    except Exception as e:
        print()
        print("=" * 80)
        print("ОШИБКА ТЕСТА")
        print("=" * 80)
        print(f"❌ Ошибка: {e}")
        import traceback
        traceback.print_exc()
        return False
    finally:
        await amo_service.close()
        db.close()
    
    return True

if __name__ == "__main__":
    success = asyncio.run(test_sync())
    sys.exit(0 if success else 1)

