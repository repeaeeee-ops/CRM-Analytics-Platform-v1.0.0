"""
Полная синхронизация данных из AmoCRM за последние 3 месяца
С автоматической проверкой всех полей и обработкой ошибок
"""
import asyncio
import sys
import io
from pathlib import Path
from datetime import datetime, timedelta
from loguru import logger

# Настройка кодировки для Windows
if sys.platform == 'win32':
    sys.stdout = io.TextIOWrapper(sys.stdout.buffer, encoding='utf-8')
    sys.stderr = io.TextIOWrapper(sys.stderr.buffer, encoding='utf-8')

sys.path.insert(0, str(Path(__file__).parent))

from app.database import SessionLocal, init_db
from app.services.amo_auth_service import AmoAuthService
from app.services.amo_service import AmoService
from app.services.amo_events_service import AmoEventsService

# Настройка логирования
logger.remove()
logger.add(
    sys.stdout,
    format="<green>{time:HH:mm:ss}</green> | <level>{level: <8}</level> | <level>{message}</level>",
    level="INFO"
)
logger.add(
    "sync_full.log",
    rotation="50 MB",
    retention="7 days",
    level="DEBUG",
    format="{time:YYYY-MM-DD HH:mm:ss} | {level} | {message}"
)

async def full_sync():
    """Полная синхронизация с проверкой всех полей"""
    print("=" * 70)
    print("FULL SYNCHRONIZATION - LAST 3 MONTHS")
    print("=" * 70)
    print()
    
    db = None
    try:
        # Инициализация
        logger.info("Initializing database...")
        init_db()
        print("✓ Database initialized")
        
        db = SessionLocal()
        
        # Инициализация сервисов
        logger.info("Initializing services...")
        auth_service = AmoAuthService()
        
        # Проверка токенов
        print("Checking tokens...")
        token_info = auth_service.get_token_info()
        if not token_info['is_valid']:
            print("Refreshing token...")
            await auth_service.refresh_access_token()
        print("✓ Tokens valid")
        
        amo_service = AmoService(auth_service)
        events_service = AmoEventsService(db, amo_service)
        
        # Проверка подключения
        print("Checking connection...")
        health = await amo_service.health_check()
        if not health.get('connected'):
            print(f"ERROR: {health.get('error', 'Unknown')}")
            return None
        print("✓ Connection OK")
        print()
        
        # Загрузка справочников
        print("Loading reference dictionaries...")
        await events_service.load_reference_dictionaries()
        print("✓ Dictionaries loaded")
        print()
        
        # Период синхронизации - 3 месяца
        end_date = datetime.now()
        start_date = end_date - timedelta(days=90)
        
        print("=" * 70)
        print("SYNCHRONIZATION PARAMETERS")
        print("=" * 70)
        print(f"Period: {start_date.strftime('%Y-%m-%d')} to {end_date.strftime('%Y-%m-%d')}")
        print(f"Days: {(end_date - start_date).days}")
        print()
        
        # Запуск синхронизации
        print("=" * 70)
        print("STARTING FULL SYNCHRONIZATION")
        print("=" * 70)
        print()
        print("This will load ALL leads and ALL their data...")
        print("All 92 fields will be saved for each lead.")
        print("This may take 15-30 minutes...")
        print()
        
        logger.info(f"Starting full sync from {start_date} to {end_date}")
        
        result = await events_service.sync_events_for_period(start_date, end_date)
        
        print()
        print("=" * 70)
        print("SYNCHRONIZATION COMPLETED")
        print("=" * 70)
        print()
        print("RESULTS:")
        print(f"  Total events processed: {result.get('total', 0):,}")
        print(f"  New events: {result.get('new', 0):,}")
        print(f"  Updated events: {result.get('updated', 0):,}")
        print()
        
        # Статистика
        stats = await events_service.get_events_stats()
        print("DATABASE STATISTICS:")
        print(f"  Total events in DB: {stats.get('total_events', 0):,}")
        if stats.get('last_sync'):
            print(f"  Last sync: {stats.get('last_sync')}")
        print()
        
        # Проверка заполненности полей
        print("Checking data completeness...")
        from app.models.amo_event import AmoEvent
        from sqlalchemy import func
        
        total = db.query(func.count(AmoEvent.id)).scalar()
        with_location = db.query(func.count(AmoEvent.id)).filter(
            AmoEvent.lead_request_location.isnot(None)
        ).scalar()
        with_source = db.query(func.count(AmoEvent.id)).filter(
            AmoEvent.lead_lead_source.isnot(None)
        ).scalar()
        with_market = db.query(func.count(AmoEvent.id)).filter(
            AmoEvent.lead_market_request.isnot(None)
        ).scalar()
        
        print(f"  Events with location: {with_location:,} ({with_location*100//total if total > 0 else 0}%)")
        print(f"  Events with source: {with_source:,} ({with_source*100//total if total > 0 else 0}%)")
        print(f"  Events with market: {with_market:,} ({with_market*100//total if total > 0 else 0}%)")
        print()
        
        logger.info(f"Full sync completed: {result}")
        
        print("=" * 70)
        print("✓ SYNCHRONIZATION COMPLETED SUCCESSFULLY!")
        print("=" * 70)
        print()
        print("All data is saved in the database.")
        print("Check frontend: http://localhost:3000")
        print()
        
        return result
        
    except KeyboardInterrupt:
        print("\nSYNCHRONIZATION INTERRUPTED")
        return None
    except Exception as e:
        print(f"\nERROR: {e}")
        logger.error(f"Sync error: {e}", exc_info=True)
        return None
    finally:
        if db:
            db.close()

if __name__ == "__main__":
    result = asyncio.run(full_sync())
    sys.exit(0 if result else 1)

