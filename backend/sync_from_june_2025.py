"""
Скрипт для синхронизации данных из AmoCRM с 1 июня 2025 по текущую дату

Использование:
    python sync_from_june_2025.py

Или через API:
    curl -X POST "http://localhost:3000/amo-events/sync?start_date=2025-06-01&end_date=2025-12-15"
"""
import asyncio
import sys
import datetime
import requests
from datetime import datetime as dt, date
from pathlib import Path

# Add parent directory to path
sys.path.insert(0, str(Path(__file__).parent))

from app.database import SessionLocal
from app.services.amo_auth_service import AmoAuthService
from app.services.amo_service import AmoService
from app.services.amo_events_service import AmoEventsService
from loguru import logger

# Configure logger
logger.add(
    "sync_from_june_2025.log",
    rotation="10 MB",
    level="INFO",
    format="{time:YYYY-MM-DD HH:mm:ss} | {level} | {message}"
)

# BASE_URL для API запросов
# ИСПРАВЛЕНО: Определяем порт из переменной окружения или используем 8000 по умолчанию
# (согласно main.py, где FastAPI запускается на 8000, но может быть переопределен через PORT)
import os
BASE_URL = f"http://localhost:{os.getenv('PORT', 8000)}"


def sync_from_june_2025_via_api():
    """
    Синхронизация всех данных из AmoCRM через API эндпоинт
    Использует POST /amo-events/sync?start_date=...&end_date=...
    """
    import requests
    
    # Период синхронизации
    start_date = "2025-06-01"
    end_date = date.today().isoformat()
    
    # Формируем URL
    url = f"{BASE_URL}/amo-events/sync?start_date={start_date}&end_date={end_date}"
    
    logger.info("=" * 80)
    logger.info("🚀 НАЧАЛО СИНХРОНИЗАЦИИ ИЗ AMOCRM (через API)")
    logger.info("=" * 80)
    logger.info(f"📅 Период синхронизации: {start_date} → {end_date}")
    logger.info(f"🌐 Backend URL: {BASE_URL}")
    logger.info(f"🔗 Endpoint: {url}")
    logger.info("")
    
    # Проверка доступности backend
    logger.info("🔍 Проверка доступности backend...")
    try:
        health_response = requests.get(f"{BASE_URL}/health", timeout=5)
        if health_response.status_code == 200:
            logger.info("✅ Backend доступен")
        else:
            logger.warning(f"⚠️  Backend вернул статус {health_response.status_code}")
    except requests.exceptions.RequestException as e:
        logger.error(f"❌ Backend недоступен: {e}")
        logger.error("")
        logger.error("💡 Запустите backend командой:")
        logger.error("   cd backend")
        logger.error("   python app/main.py")
        logger.error("")
        logger.error("   Или через скрипт:")
        logger.error("   .\\START_ALL.ps1")
        logger.error("")
        logger.error(f"   Backend должен быть доступен по адресу: {BASE_URL}")
        return False
    
    logger.info("")
    logger.info("=" * 80)
    logger.info("📥 ЗАПУСК СИНХРОНИЗАЦИИ")
    logger.info("=" * 80)
    logger.info("⚠️  Это может занять 10-30 минут (зависит от количества лидов)")
    logger.info("")
    
    # Запуск синхронизации
    try:
        logger.info(f"Отправка запроса: POST {url}")
        # Увеличиваем таймаут до 1 часа для больших объемов данных
        response = requests.post(url, timeout=3600)
        
        logger.info("")
        logger.info("=" * 80)
        logger.info("📊 РЕЗУЛЬТАТ СИНХРОНИЗАЦИИ")
        logger.info("=" * 80)
        logger.info(f"Status code: {response.status_code}")
        logger.info("")
        
        if response.status_code == 200:
            try:
                result = response.json()
                logger.info("✅ Синхронизация завершена успешно!")
                logger.info("")
                logger.info("Результаты:")
                if isinstance(result, dict):
                    if 'message' in result:
                        logger.info(f"  {result['message']}")
                    if 'period' in result:
                        period = result['period']
                        logger.info(f"  Период: {period.get('start', 'N/A')} → {period.get('end', 'N/A')}")
                        logger.info(f"  Дней: {period.get('days', 'N/A')}")
                    if 'results' in result:
                        results = result['results']
                        logger.info(f"  Всего обработано: {results.get('total', 0)}")
                        logger.info(f"  Новых: {results.get('new', 0)}")
                        logger.info(f"  Обновлено: {results.get('updated', 0)}")
                logger.info("")
                logger.info("💾 Все данные сохранены в таблицу amo_events:")
                logger.info("   - 92 поля заполнены как обычно")
                logger.info("   - Дополнительные данные (контакты, компании, заметки, задачи)")
                logger.info("     сохранены в raw_json для будущей аналитики")
                return True
            except ValueError:
                logger.warning("Не удалось распарсить JSON ответ")
                logger.info("Ответ (первые 1000 символов):")
                logger.info(response.text[:1000])
                return False
        else:
            logger.error(f"❌ Ошибка синхронизации (статус {response.status_code})")
            logger.error("")
            logger.error("Ответ (первые 1000 символов):")
            logger.error(response.text[:1000])
            return False
            
    except requests.exceptions.Timeout:
        logger.warning("⏱️  Таймаут запроса (синхронизация заняла более 1 часа)")
        logger.info("")
        logger.info("💡 Это нормально для больших объемов данных.")
        logger.info("   Синхронизация продолжается на backend.")
        logger.info("   Проверьте логи backend для прогресса.")
        return False
        
    except requests.exceptions.RequestException as e:
        logger.error(f"❌ Ошибка при запросе: {e}")
        logger.error("")
        logger.error("💡 Проверьте:")
        logger.error("   1. Backend запущен и доступен")
        logger.error(f"   2. URL правильный: {BASE_URL}")
        logger.error("   3. Нет проблем с сетью")
        return False


async def sync_from_june_2025():
    """
    Синхронизация всех данных из AmoCRM с 1 июня 2025 по текущую дату
    (Прямой вызов сервисов - используется если API недоступен)
    """
    db = SessionLocal()
    
    try:
        logger.info("=" * 80)
        logger.info("🚀 НАЧАЛО СИНХРОНИЗАЦИИ ИЗ AMOCRM (прямой вызов)")
        logger.info("=" * 80)
        
        # Период синхронизации
        start_date = datetime(2025, 6, 1)  # 1 июня 2025
        end_date = datetime.now()  # Текущая дата
        
        logger.info(f"📅 Период синхронизации: {start_date.date()} → {end_date.date()}")
        logger.info(f"📊 Дней для синхронизации: {(end_date - start_date).days}")
        
        # Инициализация сервисов
        logger.info("🔧 Инициализация сервисов...")
        auth_service = AmoAuthService()
        amo_service = AmoService(auth_service)
        events_service = AmoEventsService(db, amo_service)
        
        # Проверка подключения к AmoCRM
        logger.info("🔍 Проверка подключения к AmoCRM...")
        health = await amo_service.health_check()
        if not health.get('connected'):
            logger.error("❌ Не удалось подключиться к AmoCRM!")
            logger.error(f"Ошибка: {health.get('error', 'Unknown error')}")
            return False
        
        logger.info("✅ Подключение к AmoCRM успешно")
        
        # Загрузка справочников (пользователи, воронки, статусы)
        logger.info("📚 Загрузка справочников из AmoCRM...")
        await events_service.load_reference_dictionaries()
        logger.info("✅ Справочники загружены")
        
        # Начало синхронизации
        logger.info("=" * 80)
        logger.info("📥 НАЧАЛО СИНХРОНИЗАЦИИ ДАННЫХ")
        logger.info("=" * 80)
        logger.info("⚠️  Это может занять некоторое время...")
        logger.info("")
        
        # Запуск синхронизации
        result = await events_service.sync_events_for_period(start_date, end_date)
        
        # Результаты
        logger.info("")
        logger.info("=" * 80)
        logger.info("✅ СИНХРОНИЗАЦИЯ ЗАВЕРШЕНА")
        logger.info("=" * 80)
        logger.info(f"📊 Всего обработано событий: {result.get('total', 0)}")
        logger.info(f"🆕 Новых событий: {result.get('new', 0)}")
        logger.info(f"🔄 Обновлено событий: {result.get('updated', 0)}")
        logger.info("")
        logger.info("💾 Все данные сохранены в таблицу amo_events:")
        logger.info("   - 92 поля заполнены как обычно")
        logger.info("   - Дополнительные данные (контакты, компании, заметки, задачи)")
        logger.info("     сохранены в raw_json для будущей аналитики")
        logger.info("")
        logger.info("✅ Готово! Данные доступны на дашборде.")
        
        return True
    
    except Exception as e:
        logger.error("=" * 80)
        logger.error("❌ ОШИБКА ПРИ СИНХРОНИЗАЦИИ")
        logger.error("=" * 80)
        logger.error(f"Ошибка: {e}")
        logger.error("", exc_info=True)
        db.rollback()
        return False
    
    finally:
        db.close()


if __name__ == "__main__":
    print("=" * 80)
    print("🚀 СИНХРОНИЗАЦИЯ ДАННЫХ ИЗ AMOCRM")
    print("=" * 80)
    print("Период: 1 июня 2025 → текущая дата")
    print("")
    print("⚠️  Внимание: синхронизация может занять некоторое время")
    print("   (зависит от количества лидов за период)")
    print("")
    
    # Сначала пробуем через API (если backend запущен)
    print("🔍 Попытка синхронизации через API...")
    try:
        success = sync_from_june_2025_via_api()
        if success:
            print("\n✅ Синхронизация завершена успешно через API!")
            sys.exit(0)
        else:
            print("\n⚠️  API недоступен, пробуем прямой вызов...")
            print("")
    except Exception as e:
        logger.error(f"Ошибка при синхронизации через API: {e}")
        print("\n⚠️  Ошибка при синхронизации через API, пробуем прямой вызов...")
        print("")
    
    # Если API не сработал, используем прямой вызов
    print("Нажмите Enter для начала синхронизации (прямой вызов) или Ctrl+C для отмены...")
    try:
        input()
    except KeyboardInterrupt:
        print("\n❌ Отменено пользователем")
        sys.exit(0)
    
    # Запуск синхронизации через прямой вызов
    success = asyncio.run(sync_from_june_2025())
    
    if success:
        print("\n✅ Синхронизация завершена успешно!")
        sys.exit(0)
    else:
        print("\n❌ Синхронизация завершена с ошибками. Проверьте логи.")
        sys.exit(1)

