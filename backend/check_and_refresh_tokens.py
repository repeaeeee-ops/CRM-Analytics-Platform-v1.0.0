"""
Скрипт для проверки подключения к AmoCRM и обновления токенов
Проверяет валидность токенов и обновляет их при необходимости
"""
import asyncio
import sys
import io
from pathlib import Path
from datetime import datetime

# Настройка кодировки для Windows
if sys.platform == 'win32':
    sys.stdout = io.TextIOWrapper(sys.stdout.buffer, encoding='utf-8')
    sys.stderr = io.TextIOWrapper(sys.stderr.buffer, encoding='utf-8')

sys.path.insert(0, str(Path(__file__).parent))

from loguru import logger
from app.services.amo_auth_service import AmoAuthService
from app.services.amo_service import AmoService

async def check_connection():
    """Проверить подключение к AmoCRM и обновить токены при необходимости"""
    print("=" * 70)
    print("🔍 ПРОВЕРКА ПОДКЛЮЧЕНИЯ К AMOCRM")
    print("=" * 70)
    print()
    
    try:
        # Инициализация сервиса аутентификации
        logger.info("🔐 Инициализация AmoAuthService...")
        auth_service = AmoAuthService()
        
        # Получить информацию о токенах
        token_info = auth_service.get_token_info()
        auth_status = auth_service.get_auth_status()
        
        print("📋 ТЕКУЩИЙ СТАТУС ТОКЕНОВ:")
        print(f"   ✅ Access token: {'Есть' if token_info['has_access_token'] else '❌ Отсутствует'}")
        print(f"   ✅ Refresh token: {'Есть' if token_info['has_refresh_token'] else '❌ Отсутствует'}")
        print(f"   ✅ Токен валиден: {'Да' if token_info['is_valid'] else '❌ Нет'}")
        
        if token_info['expires_at']:
            expires_dt = datetime.fromtimestamp(token_info['expires_at'])
            time_left = token_info['time_until_expiry']
            hours_left = time_left // 3600
            minutes_left = (time_left % 3600) // 60
            print(f"   ⏰ Истекает: {expires_dt.strftime('%Y-%m-%d %H:%M:%S')}")
            print(f"   ⏰ Осталось: {hours_left}ч {minutes_left}м")
        
        print()
        
        # Проверить, нужно ли обновление
        if auth_status['needs_authentication']:
            print("⚠️  ТОКЕН ИСТЕК ИЛИ ОТСУТСТВУЕТ")
            print("🔄 Попытка обновления токена...")
            print()
            
            success = await auth_service.refresh_access_token()
            
            if success:
                print("✅ ТОКЕН УСПЕШНО ОБНОВЛЕН!")
                new_info = auth_service.get_token_info()
                if new_info['expires_at']:
                    new_expires = datetime.fromtimestamp(new_info['expires_at'])
                    print(f"   Новое время истечения: {new_expires.strftime('%Y-%m-%d %H:%M:%S')}")
            else:
                print("❌ НЕ УДАЛОСЬ ОБНОВИТЬ ТОКЕН")
                print()
                print("🔗 Для повторной авторизации перейдите по ссылке:")
                print(f"   {auth_service.get_auth_url()}")
                return False
        else:
            print("✅ ТОКЕН ВАЛИДЕН, ОБНОВЛЕНИЕ НЕ ТРЕБУЕТСЯ")
        
        print()
        print("=" * 70)
        print("🧪 ПРОВЕРКА ПОДКЛЮЧЕНИЯ К API")
        print("=" * 70)
        print()
        
        # Проверить подключение к API
        logger.info("🚀 Инициализация AmoService...")
        amo_service = AmoService(auth_service)
        
        print("📡 Проверка подключения к AmoCRM API...")
        health = await amo_service.health_check()
        
        print()
        if health.get('status') == 'healthy' and health.get('connected'):
            print("✅ ПОДКЛЮЧЕНИЕ УСПЕШНО!")
            print(f"   Статус: {health.get('status')}")
            print(f"   Подключено: {health.get('connected')}")
            print(f"   Токен валиден: {health.get('token_valid')}")
            print(f"   Base URL: {health.get('base_url')}")
            print()
            
            # Попробовать получить список пользователей
            print("👥 Получение списка пользователей...")
            users_response = await amo_service.get_users()
            if users_response and '_embedded' in users_response:
                users = users_response['_embedded'].get('users', [])
                print(f"   ✅ Найдено пользователей: {len(users)}")
                if users:
                    print(f"   Пример: {users[0].get('name', 'Unknown')}")
            else:
                print("   ⚠️  Не удалось получить список пользователей")
            
            print()
            print("=" * 70)
            print("✅ ВСЕ ПРОВЕРКИ ПРОЙДЕНЫ УСПЕШНО!")
            print("=" * 70)
            return True
        else:
            print("❌ ПОДКЛЮЧЕНИЕ НЕ УДАЛОСЬ")
            print(f"   Статус: {health.get('status')}")
            print(f"   Ошибка: {health.get('error', 'Unknown error')}")
            return False
            
    except Exception as e:
        print()
        print("=" * 70)
        print("❌ ОШИБКА ПРИ ПРОВЕРКЕ")
        print("=" * 70)
        print(f"Ошибка: {e}")
        logger.exception(e)
        return False

if __name__ == "__main__":
    success = asyncio.run(check_connection())
    if success:
        print("\n✅ Готово к синхронизации данных!")
        sys.exit(0)
    else:
        print("\n❌ Требуется настройка подключения")
        sys.exit(1)

