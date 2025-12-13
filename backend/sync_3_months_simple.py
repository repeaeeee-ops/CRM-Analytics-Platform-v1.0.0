"""
Упрощенный скрипт синхронизации данных из AmoCRM за последние 3 месяца
С выводом прогресса в реальном времени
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
logger.remove()  # Удалить стандартный handler
logger.add(
    sys.stdout,
    format="<green>{time:HH:mm:ss}</green> | <level>{level: <8}</level> | <level>{message}</level>",
    level="INFO"
)
logger.add(
    "sync_3_months.log",
    rotation="10 MB",
    retention="7 days",
    level="DEBUG",
    format="{time:YYYY-MM-DD HH:mm:ss} | {level} | {message}"
)

async def sync_3_months():
    """Синхронизация данных за последние 3 месяца"""
    print("=" * 70)
    print("SYNCHRONIZATION OF AMOCRM DATA FOR LAST 3 MONTHS")
    print("=" * 70)
    print()
    
    db = None
    try:
        # Инициализация базы данных
        logger.info("Initializing database...")
        init_db()
        print("✓ Database initialized")
        
        # Создание сессии БД
        db = SessionLocal()
        
        # Инициализация сервисов
        logger.info("Initializing services...")
        auth_service = AmoAuthService()
        
        # Проверка и обновление токенов
        print("Checking tokens...")
        token_info = auth_service.get_token_info()
        
        if not token_info['is_valid']:
            print("Token expired, refreshing...")
            success = await auth_service.refresh_access_token()
            if not success:
                print("ERROR: Could not refresh token!")
                print(f"Authorization URL: {auth_service.get_auth_url()}")
                return None
            print("✓ Token refreshed")
        else:
            print("✓ Token is valid")
        
        print()
        
        amo_service = AmoService(auth_service)
        events_service = AmoEventsService(db, amo_service)
        
        # Проверка подключения
        print("Checking connection to AmoCRM...")
        health = await amo_service.health_check()
        if not health.get('connected'):
            print(f"ERROR: Could not connect: {health.get('error', 'Unknown')}")
            return None
        print("✓ Connection established")
        print()
        
        # Загрузка справочников
        print("Loading reference dictionaries (users, pipelines, statuses)...")
        await events_service.load_reference_dictionaries()
        print("✓ Reference dictionaries loaded")
        print()
        
        # Определение периода синхронизации (3 месяца)
        end_date = datetime.now()
        start_date = end_date - timedelta(days=90)  # 3 месяца = ~90 дней
        
        print("=" * 70)
        print("SYNCHRONIZATION PARAMETERS")
        print("=" * 70)
        print(f"Start: {start_date.strftime('%Y-%m-%d %H:%M:%S')}")
        print(f"End:   {end_date.strftime('%Y-%m-%d %H:%M:%S')}")
        print(f"Period: {(end_date - start_date).days} days")
        print()
        
        # Запуск синхронизации
        print("=" * 70)
        print("STARTING SYNCHRONIZATION")
        print("=" * 70)
        print()
        print("This may take several minutes...")
        print()
        
        logger.info(f"Starting sync from {start_date} to {end_date}")
        
        result = await events_service.sync_events_for_period(start_date, end_date)
        
        print()
        print("=" * 70)
        print("SYNCHRONIZATION COMPLETED")
        print("=" * 70)
        print()
        print("RESULTS:")
        print(f"  Total processed: {result.get('total', 0)} events")
        print(f"  New:             {result.get('new', 0)} events")
        print(f"  Updated:         {result.get('updated', 0)} events")
        print()
        
        # Получить статистику
        stats = await events_service.get_events_stats()
        print("DATABASE STATISTICS:")
        print(f"  Total events in DB: {stats.get('total_events', 0)}")
        if stats.get('last_sync'):
            print(f"  Last sync: {stats.get('last_sync')}")
        print()
        
        logger.info(f"Sync completed: {result}")
        
        return result
        
    except KeyboardInterrupt:
        print()
        print("SYNCHRONIZATION INTERRUPTED BY USER")
        logger.warning("Sync interrupted by user")
        return None
        
    except Exception as e:
        print()
        print("=" * 70)
        print("ERROR DURING SYNCHRONIZATION")
        print("=" * 70)
        print(f"Error: {e}")
        logger.error(f"Sync error: {e}", exc_info=True)
        
        # Попытка обновить токен при ошибке 401
        if "401" in str(e) or "Unauthorized" in str(e):
            print()
            print("Attempting to refresh token...")
            try:
                auth_service = AmoAuthService()
                success = await auth_service.refresh_access_token()
                if success:
                    print("✓ Token refreshed, please run sync again")
                else:
                    print("ERROR: Could not refresh token")
            except:
                pass
        
        return None
        
    finally:
        if db:
            db.close()
            logger.info("Database session closed")

if __name__ == "__main__":
    print()
    result = asyncio.run(sync_3_months())
    print()
    
    if result:
        print("=" * 70)
        print("SYNCHRONIZATION COMPLETED SUCCESSFULLY!")
        print("=" * 70)
        print()
        print("Data is available in the database")
        print("Check data on frontend: http://localhost:3000")
        print()
        sys.exit(0)
    else:
        print("=" * 70)
        print("SYNCHRONIZATION COMPLETED WITH ERRORS")
        print("=" * 70)
        print()
        print("Check logs in sync_3_months.log file")
        print()
        sys.exit(1)

