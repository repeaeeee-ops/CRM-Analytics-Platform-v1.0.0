"""
Скрипт для синхронизации данных из AmoCRM через API
Использует эндпоинт /amo-events/sync

Использование:
    python sync_via_api.py
"""
import datetime
import requests
import time
import sys
import os

# Устанавливаем UTF-8 для консоли Windows
if sys.platform == 'win32':
    os.system('chcp 65001 >nul')

# BASE_URL для API запросов
BASE_URL = "http://localhost:3000"  # Backend работает на порту 3000

# Период синхронизации
start_date = "2025-06-01"
end_date = datetime.date.today().isoformat()

# Формируем URL
url = f"{BASE_URL}/amo-events/sync?start_date={start_date}&end_date={end_date}"

print("=" * 80)
print("🚀 СИНХРОНИЗАЦИЯ ДАННЫХ ИЗ AMOCRM")
print("=" * 80)
print(f"📅 Период: {start_date} → {end_date}")
print(f"🌐 Backend URL: {BASE_URL}")
print(f"🔗 Endpoint: {url}")
print("")
print("⚠️  Внимание: синхронизация может занять 10-30 минут")
print("   (зависит от количества лидов за период)")
print("")

# Проверка доступности backend
print("🔍 Проверка доступности backend...")
try:
    health_response = requests.get(f"{BASE_URL}/health", timeout=5)
    if health_response.status_code == 200:
        print("✅ Backend доступен")
    else:
        print(f"⚠️  Backend вернул статус {health_response.status_code}")
except requests.exceptions.RequestException as e:
    print(f"❌ Backend недоступен: {e}")
    print("")
    print("💡 Запустите backend командой:")
    print("   cd backend")
    print("   python app/main.py")
    print("")
    print("   Или через скрипт:")
    print("   .\\START_ALL.ps1")
    sys.exit(1)

print("")
print("Нажмите Enter для начала синхронизации или Ctrl+C для отмены...")
try:
    input()
except KeyboardInterrupt:
    print("\n❌ Отменено пользователем")
    sys.exit(0)

print("")
print("=" * 80)
print("📥 ЗАПУСК СИНХРОНИЗАЦИИ")
print("=" * 80)
print("")

# Запуск синхронизации
try:
    print(f"Отправка запроса: POST {url}")
    print("Ожидание ответа...")
    print("")
    
    # Делаем POST запрос с таймаутом (синхронизация может быть долгой)
    # Увеличиваем таймаут до 1 часа для больших объемов данных
    response = requests.post(url, timeout=3600)
    
    print("=" * 80)
    print("📊 РЕЗУЛЬТАТ СИНХРОНИЗАЦИИ")
    print("=" * 80)
    print(f"Status code: {response.status_code}")
    print("")
    
    if response.status_code == 200:
        try:
            result = response.json()
            print("✅ Синхронизация завершена успешно!")
            print("")
            print("Результаты:")
            if isinstance(result, dict):
                if 'message' in result:
                    print(f"  {result['message']}")
                if 'period' in result:
                    period = result['period']
                    print(f"  Период: {period.get('start', 'N/A')} → {period.get('end', 'N/A')}")
                    print(f"  Дней: {period.get('days', 'N/A')}")
                if 'results' in result:
                    results = result['results']
                    print(f"  Всего обработано: {results.get('total', 0)}")
                    print(f"  Новых: {results.get('new', 0)}")
                    print(f"  Обновлено: {results.get('updated', 0)}")
            else:
                print(f"  {result}")
        except ValueError:
            print("Ответ (первые 1000 символов):")
            print(response.text[:1000])
    else:
        print(f"❌ Ошибка синхронизации (статус {response.status_code})")
        print("")
        print("Ответ (первые 1000 символов):")
        print(response.text[:1000])
        
        if response.status_code == 500:
            print("")
            print("💡 Возможные причины:")
            print("   - Проблемы с подключением к AmoCRM")
            print("   - Неверные токены доступа")
            print("   - Ошибка в коде синхронизации")
            print("")
            print("Проверьте логи backend для деталей")

except requests.exceptions.Timeout:
    print("")
    print("⏱️  Таймаут запроса (синхронизация заняла более 1 часа)")
    print("")
    print("💡 Это нормально для больших объемов данных.")
    print("   Синхронизация продолжается на backend.")
    print("   Проверьте логи backend для прогресса.")
    
except requests.exceptions.RequestException as e:
    print("")
    print(f"❌ Ошибка при запросе: {e}")
    print("")
    print("💡 Проверьте:")
    print("   1. Backend запущен и доступен")
    print("   2. URL правильный: http://localhost:3000")
    print("   3. Нет проблем с сетью")

print("")
print("=" * 80)
print("✅ Готово!")
print("=" * 80)

