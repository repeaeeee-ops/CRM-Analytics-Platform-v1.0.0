"""
Скрипт синхронизации данных из AmoCRM за последние 3 месяца
С обработкой ошибок, обновлением токенов и предотвращением конфликтов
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
logger.add(
    "sync_3_months.log",
    rotation="10 MB",
    retention="7 days",
    level="INFO",
    format="{time:YYYY-MM-DD HH:mm:ss} | {level} | {message}"
)

async def sync_3_months():
    """Синхронизация данных за последние 3 месяца"""
    print("=" * 70)
    print("🔄 СИНХРОНИЗАЦИЯ ДАННЫХ ИЗ AMOCRM")
    print("=" * 70)
    print()
    
    db = None
    try:
        # Инициализация базы данных
        logger.info("📦 Инициализация базы данных...")
        init_db()
        print("✅ База данных инициализирована")
        
        # Создание сессии БД
        db = SessionLocal()
        
        # Инициализация сервисов
        logger.info("🔐 Инициализация сервисов...")
        auth_service = AmoAuthService()
        
        # Проверка и обновление токенов перед началом синхронизации
        print("🔍 Проверка токенов...")
        token_info = auth_service.get_token_info()
        
        if not token_info['is_valid']:
            print("⚠️  Токен истек, обновление...")
            success = await auth_service.refresh_access_token()
            if not success:
                print("❌ Не удалось обновить токен!")
                print(f"🔗 Для авторизации перейдите: {auth_service.get_auth_url()}")
                return None
            print("✅ Токен обновлен")
        else:
            print("✅ Токен валиден")
        
        print()
        
        amo_service = AmoService(auth_service)
        events_service = AmoEventsService(db, amo_service)
        
        # Проверка подключения
        print("📡 Проверка подключения к AmoCRM...")
        health = await amo_service.health_check()
        if not health.get('connected'):
            print(f"❌ Не удалось подключиться: {health.get('error', 'Unknown')}")
            return None
        print("✅ Подключение установлено")
        print()
        
        # Загрузка справочников (пользователи, воронки, статусы)
        print("📚 Загрузка справочников (пользователи, воронки, статусы)...")
        await events_service.load_reference_dictionaries()
        print("✅ Справочники загружены")
        print()
        
        # Определение периода синхронизации (3 месяца)
        end_date = datetime.now()
        start_date = end_date - timedelta(days=90)  # 3 месяца = ~90 дней
        
        print("=" * 70)
        print("📅 ПАРАМЕТРЫ СИНХРОНИЗАЦИИ")
        print("=" * 70)
        print(f"   Начало: {start_date.strftime('%Y-%m-%d %H:%M:%S')}")
        print(f"   Конец:   {end_date.strftime('%Y-%m-%d %H:%M:%S')}")
        print(f"   Период:  {(end_date - start_date).days} дней")
        print()
        
        # Запуск синхронизации
        print("=" * 70)
        print("🚀 НАЧАЛО СИНХРОНИЗАЦИИ")
        print("=" * 70)
        print()
        
        logger.info(f"Начало синхронизации с {start_date} по {end_date}")
        
        result = await events_service.sync_events_for_period(start_date, end_date)
        
        print()
        print("=" * 70)
        print("✅ СИНХРОНИЗАЦИЯ ЗАВЕРШЕНА")
        print("=" * 70)
        print()
        print(f"📊 РЕЗУЛЬТАТЫ:")
        print(f"   Всего обработано: {result.get('total', 0)} событий")
        print(f"   Новых:            {result.get('new', 0)} событий")
        print(f"   Обновлено:        {result.get('updated', 0)} событий")
        print()
        
        # Получить статистику
        stats = await events_service.get_events_stats()
        print(f"📈 СТАТИСТИКА БАЗЫ ДАННЫХ:")
        print(f"   Всего событий в БД: {stats.get('total_events', 0)}")
        if stats.get('last_sync'):
            print(f"   Последняя синхронизация: {stats.get('last_sync')}")
        print()
        
        logger.info(f"Синхронизация завершена: {result}")
        
        return result
        
    except KeyboardInterrupt:
        print()
        print("⚠️  СИНХРОНИЗАЦИЯ ПРЕРВАНА ПОЛЬЗОВАТЕЛЕМ")
        logger.warning("Синхронизация прервана пользователем")
        return None
        
    except Exception as e:
        print()
        print("=" * 70)
        print("❌ ОШИБКА ПРИ СИНХРОНИЗАЦИИ")
        print("=" * 70)
        print(f"Ошибка: {e}")
        logger.error(f"Ошибка синхронизации: {e}", exc_info=True)
        
        # Попытка обновить токен при ошибке 401
        if "401" in str(e) or "Unauthorized" in str(e):
            print()
            print("🔄 Попытка обновления токена...")
            try:
                auth_service = AmoAuthService()
                success = await auth_service.refresh_access_token()
                if success:
                    print("✅ Токен обновлен, попробуйте запустить синхронизацию снова")
                else:
                    print("❌ Не удалось обновить токен")
            except:
                pass
        
        return None
        
    finally:
        if db:
            db.close()
            logger.info("Сессия БД закрыта")

if __name__ == "__main__":
    print()
    result = asyncio.run(sync_3_months())
    print()
    
    if result:
        print("=" * 70)
        print("✅ СИНХРОНИЗАЦИЯ УСПЕШНО ЗАВЕРШЕНА!")
        print("=" * 70)
        print()
        print("📊 Данные доступны в базе данных")
        print("🌐 Проверьте данные на фронтенде: http://localhost:3000")
        print()
        sys.exit(0)
    else:
        print("=" * 70)
        print("❌ СИНХРОНИЗАЦИЯ ЗАВЕРШИЛАСЬ С ОШИБКАМИ")
        print("=" * 70)
        print()
        print("📝 Проверьте логи в файле sync_3_months.log")
        print()
        sys.exit(1)

