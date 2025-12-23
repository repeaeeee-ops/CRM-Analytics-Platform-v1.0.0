"""
Полная историческая синхронизация всех данных из amoCRM
Загружает данные с самого начала истории аккаунта пакетами по периодам
"""
import sys
import os
from pathlib import Path
import asyncio
import time
from datetime import datetime, timedelta
from zoneinfo import ZoneInfo
from typing import Optional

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
from app.models.amo_event import AmoEvent
from sqlalchemy import func

async def run_full_historical_sync(earliest_date: Optional[datetime] = None, period_days: int = 30):
    """
    Запуск полной исторической синхронизации
    
    Args:
        earliest_date: Самая ранняя дата для синхронизации (если None, будет определена автоматически)
        period_days: Размер периода в днях (по умолчанию 30 = месяц)
    """
    print("="*80)
    print("ПОЛНАЯ ИСТОРИЧЕСКАЯ СИНХРОНИЗАЦИЯ AMOCRM -> SQLITE")
    print("="*80)
    print()
    print("ОСОБЕННОСТИ:")
    print("  ✅ Пакетная загрузка по периодам (безопасно для больших объёмов)")
    print("  ✅ Автоматическое определение самой ранней даты")
    print("  ✅ Продолжение после ошибок (не падает на одном периоде)")
    print("  ✅ Checkpoint система для каждого периода")
    print("  ✅ Полное логирование прогресса")
    print()
    
    # Initialize database
    print("Инициализация базы данных...")
    init_db()
    db = next(get_db())
    
    try:
        # Get initial counts
        initial_events = db.query(func.count(AmoEvent.id)).scalar()
        initial_leads = db.query(func.count(func.distinct(AmoEvent.lead_id))).filter(AmoEvent.lead_id.isnot(None)).scalar()
        
        # Get date range from database
        earliest_event = db.query(AmoEvent).order_by(AmoEvent.date_created.asc()).first()
        latest_event = db.query(AmoEvent).order_by(AmoEvent.date_created.desc()).first()
        
        print(f"Начальное состояние БД:")
        print(f"  Events: {initial_events:,}")
        print(f"  Leads: {initial_leads:,}")
        if earliest_event:
            print(f"  Самая ранняя дата в БД: {earliest_event.date_created.strftime('%Y-%m-%d %H:%M:%S')}")
        if latest_event:
            print(f"  Самая поздняя дата в БД: {latest_event.date_created.strftime('%Y-%m-%d %H:%M:%S')}")
        print()
        
        # Create services
        print("Создание сервисов...")
        auth_service = AmoAuthService()
        rate_limiter = RateLimiter(rps=50.0)
        amo_service = AmoService(auth_service, rate_limiter=rate_limiter, concurrency=25)
        events_service = AmoEventsService(db, amo_service, batch_size=5000, use_queue_writer=True)
        print("✅ Сервисы созданы")
        print()
        
        # Determine date range
        if earliest_date is None:
            print("🔍 Определение самой ранней даты в amoCRM...")
            # Получаем первые лиды для определения самой ранней даты
            sample_leads = await amo_service.get_leads(filters=None, limit=250, page=1)
            if sample_leads:
                # Ищем самую раннюю дату в первых лидах
                earliest_lead_date = None
                for lead in sample_leads:
                    lead_updated = lead.get('updated_at')
                    lead_created = lead.get('created_at')
                    if lead_updated:
                        lead_date = datetime.fromtimestamp(lead_updated, tz=ZoneInfo('UTC'))
                        if earliest_lead_date is None or lead_date < earliest_lead_date:
                            earliest_lead_date = lead_date
                    if lead_created:
                        lead_date = datetime.fromtimestamp(lead_created, tz=ZoneInfo('UTC'))
                        if earliest_lead_date is None or lead_date < earliest_lead_date:
                            earliest_lead_date = lead_date
                
                if earliest_lead_date:
                    # Отступаем на 1 год назад для безопасности (на случай если есть более старые данные)
                    earliest_date = earliest_lead_date - timedelta(days=365)
                    print(f"   Найдена ранняя дата: {earliest_lead_date.strftime('%Y-%m-%d')}")
                    print(f"   Начало синхронизации: {earliest_date.strftime('%Y-%m-%d')} (с запасом 1 год)")
                else:
                    # Fallback: 5 лет назад
                    earliest_date = datetime.now() - timedelta(days=5*365)
                    print(f"   ⚠️  Не удалось определить дату, используем: {earliest_date.strftime('%Y-%m-%d')} (5 лет назад)")
            else:
                # Fallback: 5 лет назад
                earliest_date = datetime.now() - timedelta(days=5*365)
                print(f"   ⚠️  Не удалось получить лиды, используем: {earliest_date.strftime('%Y-%m-%d')} (5 лет назад)")
        else:
            print(f"Используется указанная дата: {earliest_date.strftime('%Y-%m-%d')}")
        
        end_date = datetime.now()
        
        print()
        print(f"📅 Период синхронизации:")
        print(f"   Начало: {earliest_date.strftime('%Y-%m-%d %H:%M:%S')}")
        print(f"   Конец: {end_date.strftime('%Y-%m-%d %H:%M:%S')}")
        print(f"   Размер периода: {period_days} дней")
        
        total_days = (end_date - earliest_date).days
        estimated_periods = (total_days + period_days - 1) // period_days
        print(f"   Оценочное количество периодов: ~{estimated_periods}")
        print()
        
        # Performance tracking
        sync_start_time = time.time()
        last_progress_time = [sync_start_time]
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
        
        # Run batch sync
        print("="*80)
        print("ЗАПУСК ПАКЕТНОЙ СИНХРОНИЗАЦИИ")
        print("="*80)
        print()
        
        result = await events_service.sync_events_batch_by_periods(
            start_date=earliest_date,
            end_date=end_date,
            period_days=period_days,
            sync_name="full_historical_sync",
            reset_checkpoint=True,
            checkpoint_interval=100,
            progress_callback=progress_callback
        )
        
        sync_end_time = time.time()
        total_time = sync_end_time - sync_start_time
        
        # Get final counts
        final_events = db.query(func.count(AmoEvent.id)).scalar()
        final_leads = db.query(func.count(func.distinct(AmoEvent.lead_id))).filter(AmoEvent.lead_id.isnot(None)).scalar()
        
        # Get final date range
        final_earliest_event = db.query(AmoEvent).order_by(AmoEvent.date_created.asc()).first()
        final_latest_event = db.query(AmoEvent).order_by(AmoEvent.date_created.desc()).first()
        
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
        print(f"   Периодов: {result.get('periods_processed', 0)}")
        print(f"   Событий: {result.get('total', 0):,}")
        print(f"   Новых событий: {result.get('new', 0):,}")
        print(f"   Ошибок: {result.get('errors', 0)}")
        print()
        print(f"💾 Состояние БД:")
        print(f"   Events: {initial_events:,} → {final_events:,} (+{events_growth:,})")
        print(f"   Leads: {initial_leads:,} → {final_leads:,} (+{leads_growth:,})")
        if final_earliest_event:
            print(f"   Самая ранняя дата: {final_earliest_event.date_created.strftime('%Y-%m-%d %H:%M:%S')}")
        if final_latest_event:
            print(f"   Самая поздняя дата: {final_latest_event.date_created.strftime('%Y-%m-%d %H:%M:%S')}")
        print()
        
        if result.get('total', 0) > 0 and total_time > 0:
            avg_events_per_sec = result.get('total', 0) / total_time
            print(f"⚡ Производительность:")
            print(f"   Средняя скорость: {avg_events_per_sec:.2f} событий/сек")
        
        print()
        print("="*80)
        
        if result.get('total', 0) == 0:
            print("⚠️  ВНИМАНИЕ: Синхронизация завершилась без данных.")
        else:
            print("✅ Синхронизация успешно завершена!")
        
        return result
        
    except Exception as e:
        print(f"\n❌ ОШИБКА: {e}")
        import traceback
        traceback.print_exc()
        return None
    finally:
        db.close()

if __name__ == "__main__":
    import argparse
    
    parser = argparse.ArgumentParser(description='Полная историческая синхронизация amoCRM')
    parser.add_argument('--earliest-date', type=str, help='Самая ранняя дата (YYYY-MM-DD)', default=None)
    parser.add_argument('--period-days', type=int, help='Размер периода в днях', default=30)
    
    args = parser.parse_args()
    
    earliest_date = None
    if args.earliest_date:
        try:
            earliest_date = datetime.strptime(args.earliest_date, '%Y-%m-%d')
            earliest_date = earliest_date.replace(tzinfo=ZoneInfo('UTC'))
        except ValueError:
            print(f"❌ Неверный формат даты: {args.earliest_date}. Используйте YYYY-MM-DD")
            sys.exit(1)
    
    result = asyncio.run(run_full_historical_sync(earliest_date=earliest_date, period_days=args.period_days))
    
    if result:
        print("\n✅ Синхронизация завершена успешно!")
    else:
        print("\n❌ Синхронизация завершилась с ошибкой")

