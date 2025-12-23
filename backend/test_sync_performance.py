"""
Test sync performance and show metrics
"""
import sys
import os
from pathlib import Path
import asyncio
import time
from datetime import datetime, timedelta

# Add backend to path
backend_path = Path(__file__).parent
sys.path.insert(0, str(backend_path))

from app.database import get_db, init_db
from app.services.amo_auth_service import AmoAuthService
from app.services.amo_service import AmoService
from app.services.amo_events_service import AmoEventsService
from app.services.sync_utils import RateLimiter

def test_sync_performance():
    """Test sync with performance metrics"""
    print("="*80)
    print("ТЕСТ ПРОИЗВОДИТЕЛЬНОСТИ СИНХРОНИЗАЦИИ")
    print("="*80)
    print()
    
    # Initialize database
    init_db()
    db = next(get_db())
    
    try:
        # Create services
        print("Инициализация сервисов...")
        auth_service = AmoAuthService()
        rate_limiter = RateLimiter(rps=50.0)
        amo_service = AmoService(auth_service, rate_limiter=rate_limiter, concurrency=25)
        events_service = AmoEventsService(db, amo_service, batch_size=5000, use_queue_writer=True)
        
        # Get date range from DB
        from app.models.amo_event import AmoEvent
        from sqlalchemy import func
        
        min_date = db.query(func.min(AmoEvent.date_created)).scalar()
        max_date = db.query(func.max(AmoEvent.date_created)).scalar()
        
        if min_date and max_date:
            # Sync last 7 days to test performance
            start_date = (max_date - timedelta(days=7)).replace(hour=0, minute=0, second=0)
            end_date = max_date.replace(hour=23, minute=59, second=59)
        else:
            start_date = datetime.now() - timedelta(days=7)
            end_date = datetime.now()
        
        print(f"Период синхронизации: {start_date.date()} до {end_date.date()}")
        print()
        
        # Performance tracking
        performance_metrics = {
            'start_time': None,
            'end_time': None,
            'total_leads': 0,
            'total_events': 0,
            'max_rps': 0,
            'max_leads_per_sec': 0,
            'max_sqlite_ops_per_sec': 0,
            'progress_logs': []
        }
        
        def progress_callback(progress_data):
            current_time = time.time()
            if performance_metrics['start_time'] is None:
                performance_metrics['start_time'] = current_time
            
            processed = progress_data.get('processed_leads', 0)
            events = progress_data.get('saved_events', 0)
            
            # Get current stats
            rate_limiter_stats = amo_service.rate_limiter.get_stats()
            actual_rps = rate_limiter_stats.get('actual_rps', 0)
            
            # Calculate leads per second
            elapsed = current_time - performance_metrics['start_time']
            if elapsed > 0:
                leads_per_sec = processed / elapsed
            else:
                leads_per_sec = 0
            
            # Track max values
            performance_metrics['max_rps'] = max(performance_metrics['max_rps'], actual_rps)
            performance_metrics['max_leads_per_sec'] = max(performance_metrics['max_leads_per_sec'], leads_per_sec)
            
            # Store progress log
            performance_metrics['progress_logs'].append({
                'time': current_time,
                'processed_leads': processed,
                'saved_events': events,
                'rps': actual_rps,
                'leads_per_sec': leads_per_sec,
                'inflight': rate_limiter_stats.get('inflight_requests', 0)
            })
            
            timestamp = datetime.now().strftime("%H:%M:%S")
            print(f"[{timestamp}] Обработано: {processed} лидов, {events} событий | "
                  f"Скорость: {leads_per_sec:.2f} лидов/с | "
                  f"API: {actual_rps:.1f}/50.0 RPS | "
                  f"Inflight: {rate_limiter_stats.get('inflight_requests', 0)}")
        
        # Run sync
        print("Запуск синхронизации...")
        print("-"*80)
        
        sync_start = time.time()
        result = asyncio.run(
            events_service.sync_events_for_period(
                start_date=start_date,
                end_date=end_date,
                sync_name="performance_test",
                reset_checkpoint=False,  # Don't reset for test
                checkpoint_interval=50,  # More frequent logging for test
                progress_callback=progress_callback
            )
        )
        sync_end = time.time()
        
        performance_metrics['end_time'] = sync_end
        performance_metrics['total_leads'] = result.get('total', 0)
        performance_metrics['total_events'] = result.get('new', 0)
        
        # Print results
        print()
        print("="*80)
        print("РЕЗУЛЬТАТЫ ПРОИЗВОДИТЕЛЬНОСТИ")
        print("="*80)
        
        total_time = sync_end - sync_start
        print(f"Общее время: {total_time:.2f} секунд ({total_time/60:.2f} минут)")
        print(f"Обработано лидов: {performance_metrics['total_leads']}")
        print(f"Сохранено событий: {performance_metrics['total_events']}")
        
        if performance_metrics['total_leads'] > 0:
            avg_leads_per_sec = performance_metrics['total_leads'] / total_time
            print(f"Средняя скорость: {avg_leads_per_sec:.2f} лидов/сек")
            print(f"Максимальная скорость: {performance_metrics['max_leads_per_sec']:.2f} лидов/сек")
        
        print(f"Максимальный API RPS: {performance_metrics['max_rps']:.1f}/50.0")
        
        # Show last few progress logs
        if performance_metrics['progress_logs']:
            print()
            print("Последние метрики прогресса:")
            print("-"*80)
            for log in performance_metrics['progress_logs'][-5:]:
                print(f"  Лидов: {log['processed_leads']}, Событий: {log['saved_events']}, "
                      f"Скорость: {log['leads_per_sec']:.2f} лидов/с, "
                      f"API: {log['rps']:.1f} RPS, Inflight: {log['inflight']}")
        
        # Compare with old performance (estimated)
        print()
        print("="*80)
        print("СРАВНЕНИЕ С ПРЕДЫДУЩЕЙ ВЕРСИЕЙ")
        print("="*80)
        print("Старая версия (последовательная):")
        print("  - ~1-2 лида/сек (последовательно)")
        print("  - ~1-5 RPS (без параллелизма)")
        print("  - Медленные SQLite коммиты (каждое событие отдельно)")
        print()
        print("Новая версия (оптимизированная):")
        if performance_metrics['total_leads'] > 0:
            print(f"  - {avg_leads_per_sec:.2f} лидов/сек (ускорение в {avg_leads_per_sec/1.5:.1f}x)")
            print(f"  - {performance_metrics['max_rps']:.1f} RPS (ускорение в {performance_metrics['max_rps']/3:.1f}x)")
            print("  - Батчевые SQLite коммиты (5000 операций за раз)")
            print("  - Параллелизм: 25 одновременных запросов")
            print("  - Кэширование справочников")
        else:
            print("  - Нет данных для сравнения (синхронизация не загрузила данные)")
            print("  - Возможные причины: проблемы с API AmoCRM или пустой период")
        
    except Exception as e:
        print(f"\n❌ ОШИБКА: {e}")
        import traceback
        traceback.print_exc()
    finally:
        db.close()

if __name__ == "__main__":
    test_sync_performance()

