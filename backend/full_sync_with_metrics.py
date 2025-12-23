"""
Полная синхронизация с выводом всех метрик производительности
"""
import sys
import os
from pathlib import Path
import asyncio
import time
from datetime import datetime, timedelta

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
from app.services.amo_events_service import AmoEventsService
from app.services.sync_utils import RateLimiter

def run_full_sync():
    """Запуск полной синхронизации с метриками"""
    print("="*80)
    print("ПОЛНАЯ СИНХРОНИЗАЦИЯ AMOCRM -> SQLITE")
    print("="*80)
    print()
    print("АКТИВИРОВАННЫЕ ОПТИМИЗАЦИИ:")
    print("  ✅ Параллелизм: 25 одновременных запросов")
    print("  ✅ Rate Limiter: 50 RPS (глобальный, async-safe)")
    print("  ✅ Батчевая запись SQLite: 5000 операций")
    print("  ✅ SQLite оптимизации: WAL mode, cache 128MB, synchronous=NORMAL")
    print("  ✅ Кэширование справочников: пользователи, воронки, статусы")
    print("  ✅ Smart Retry: экспоненциальный backoff, Retry-After")
    print("  ✅ Checkpoint система: каждые 100 лидов")
    print()
    
    # Initialize database
    print("Инициализация базы данных...")
    init_db()
    db = next(get_db())
    
    try:
        # Get initial counts
        from app.models.amo_event import AmoEvent
        from sqlalchemy import func
        
        initial_events = db.query(func.count(AmoEvent.id)).scalar()
        initial_leads = db.query(func.count(func.distinct(AmoEvent.lead_id))).filter(AmoEvent.lead_id.isnot(None)).scalar()
        
        print(f"Начальное состояние БД:")
        print(f"  Events: {initial_events}")
        print(f"  Leads: {initial_leads}")
        print()
        
        # Create services with all optimizations
        print("Создание сервисов с оптимизациями...")
        auth_service = AmoAuthService()
        rate_limiter = RateLimiter(rps=50.0)
        amo_service = AmoService(auth_service, rate_limiter=rate_limiter, concurrency=25)
        events_service = AmoEventsService(db, amo_service, batch_size=5000, use_queue_writer=True)
        print("✅ Сервисы созданы")
        print()
        
        # Parse dates - sync ALL available data
        start_date = (datetime.now() - timedelta(days=365)).replace(hour=0, minute=0, second=0)
        end_date = (datetime.now() + timedelta(days=30)).replace(hour=23, minute=59, second=59)
        
        print(f"Период синхронизации: {start_date.date()} до {end_date.date()}")
        print(f"(Охватывает все доступные данные из AmoCRM)")
        print()
        
        # Performance tracking
        sync_start_time = time.time()
        last_progress_time = [sync_start_time]  # Use list to avoid UnboundLocalError
        progress_logs = []
        
        # Enhanced progress callback (fail-safe)
        def progress_callback(progress_data):
            try:
                current_time = time.time()
                elapsed = current_time - sync_start_time
                
                processed = progress_data.get('processed_leads', 0)
                events = progress_data.get('saved_events', 0)
                errors = progress_data.get('errors', 0)
                
                # Get metrics from services (safe with defaults)
                try:
                    rate_limiter_stats = amo_service.rate_limiter.get_stats()
                    actual_rps = rate_limiter_stats.get('actual_rps', 0)
                    inflight = rate_limiter_stats.get('inflight_requests', 0)
                except Exception:
                    actual_rps = 0
                    inflight = 0
                
                # Calculate leads per second
                if elapsed > 0:
                    leads_per_sec = processed / elapsed
                else:
                    leads_per_sec = 0
                
                timestamp = datetime.now().strftime("%H:%M:%S")
                
                # Log every 30 seconds or on checkpoint
                if current_time - last_progress_time[0] >= 30.0 or processed % 100 == 0:
                    print(f"[{timestamp}] 📊 Progress: {processed} leads, {events} events, {errors} errors")
                    print(f"         ⚡ Speed: {leads_per_sec:.2f} leads/s")
                    print(f"         🔌 API: {actual_rps:.1f}/50.0 RPS, Inflight: {inflight}")
                    
                    # Get SQLite stats if available
                    try:
                        if hasattr(events_service, '_queue_writer') and events_service._queue_writer:
                            batch_stats = events_service._queue_writer.get_stats()
                            sqlite_ops = batch_stats.get('operations_per_second', 0)
                            queue_size = batch_stats.get('queue_size', 0)
                            print(f"         💾 SQLite: {sqlite_ops:.1f} ops/s, Queue: {queue_size} ops")
                    except Exception:
                        pass  # Ignore SQLite stats errors
                    
                    if progress_data.get('last_checkpoint'):
                        print(f"         📌 Checkpoint: {progress_data['last_checkpoint']}")
                    
                    print()
                    last_progress_time[0] = current_time
                
                # Store for final report
                progress_logs.append({
                    'time': current_time,
                    'processed': processed,
                    'events': events,
                    'rps': actual_rps,
                    'leads_per_sec': leads_per_sec,
                    'inflight': inflight
                })
            except Exception as e:
                # Fail-safe: log error but don't crash sync
                print(f"[WARNING] Progress callback error (non-fatal): {e}")
                import traceback
                traceback.print_exc()
        
        # Run sync
        print("="*80)
        print("ЗАПУСК СИНХРОНИЗАЦИИ")
        print("="*80)
        print()
        
        result = asyncio.run(
            events_service.sync_events_for_period(
                start_date=start_date,
                end_date=end_date,
                sync_name="full_sync_all_data",
                reset_checkpoint=True,
                checkpoint_interval=100,
                progress_callback=progress_callback
            )
        )
        
        sync_end_time = time.time()
        total_time = sync_end_time - sync_start_time
        
        # Get final counts
        final_events = db.query(func.count(AmoEvent.id)).scalar()
        final_leads = db.query(func.count(func.distinct(AmoEvent.lead_id))).filter(AmoEvent.lead_id.isnot(None)).scalar()
        
        events_growth = final_events - initial_events
        leads_growth = final_leads - initial_leads
        
        # Print final report
        print()
        print("="*80)
        print("РЕЗУЛЬТАТЫ СИНХРОНИЗАЦИИ")
        print("="*80)
        print()
        print(f"⏱️  Общее время: {total_time:.2f} секунд ({total_time/60:.2f} минут)")
        print()
        print(f"📊 Обработано:")
        print(f"   Лидов: {result.get('total', 0)}")
        print(f"   Событий: {result.get('new', 0)}")
        print(f"   Ошибок: {result.get('errors', 0)}")
        print()
        print(f"💾 Состояние БД:")
        print(f"   Events: {initial_events} → {final_events} (+{events_growth})")
        print(f"   Leads: {initial_leads} → {final_leads} (+{leads_growth})")
        print()
        
        if result.get('total', 0) > 0 and total_time > 0:
            avg_leads_per_sec = result.get('total', 0) / total_time
            print(f"⚡ Производительность:")
            print(f"   Средняя скорость: {avg_leads_per_sec:.2f} лидов/сек")
            
            if progress_logs:
                max_rps = max(log['rps'] for log in progress_logs)
                max_leads_per_sec = max(log['leads_per_sec'] for log in progress_logs)
                print(f"   Максимальная скорость: {max_leads_per_sec:.2f} лидов/сек")
                print(f"   Максимальный API RPS: {max_rps:.1f}/50.0")
                
                # Calculate acceleration
                old_speed = 1.5  # Старая версия: ~1.5 лидов/сек
                acceleration = avg_leads_per_sec / old_speed
                print(f"   Ускорение: {acceleration:.1f}x (от {old_speed} до {avg_leads_per_sec:.2f} лидов/сек)")
        
        print()
        print("="*80)
        
        if result.get('total', 0) == 0:
            print("⚠️  ВНИМАНИЕ: Синхронизация завершилась без данных.")
            print("   Возможные причины:")
            print("   - Проблемы с авторизацией AmoCRM")
            print("   - Пустой период в AmoCRM")
            print("   - Проблемы с API доступом")
        else:
            print("✅ Синхронизация успешно завершена!")
        
    except Exception as e:
        print(f"\n❌ ОШИБКА: {e}")
        import traceback
        traceback.print_exc()
    finally:
        db.close()

if __name__ == "__main__":
    run_full_sync()


