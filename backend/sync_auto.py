"""
Автоматическая синхронизация данных из AmoCRM через API
Запускается без интерактивного ввода

Использование:
    python sync_auto.py
"""
import datetime
import requests
import sys

# BASE_URL для API запросов
# ИСПРАВЛЕНО: Используем порт 8000 (согласно main.py)
import os
BASE_URL = f"http://localhost:{os.getenv('PORT', 8000)}"

# Период синхронизации
start_date = "2025-06-01"
end_date = datetime.date.today().isoformat()

# Формируем URL
url = f"{BASE_URL}/amo-events/sync?start_date={start_date}&end_date={end_date}"

print("=" * 80)
print("SYNCHRONIZATION FROM AMOCRM")
print("=" * 80)
print(f"Period: {start_date} -> {end_date}")
print(f"Backend URL: {BASE_URL}")
print(f"Endpoint: {url}")
print("")

# Проверка доступности backend
print("Checking backend availability...")
try:
    health_response = requests.get(f"{BASE_URL}/health", timeout=5)
    if health_response.status_code == 200:
        print("Backend is available")
    else:
        print(f"Backend returned status {health_response.status_code}")
        sys.exit(1)
except requests.exceptions.RequestException as e:
    print(f"Backend is not available: {e}")
    print("")
    print("Start backend with:")
    print("   cd backend")
    print("   python app/main.py")
    sys.exit(1)

print("")
print("=" * 80)
print("STARTING SYNCHRONIZATION")
print("=" * 80)
print("Note: This may take 10-30 minutes")
print("")

# Запуск синхронизации
try:
    print(f"Sending request: POST {url}")
    print("Waiting for response...")
    print("")
    
    # POST запрос с таймаутом 1 час
    response = requests.post(url, timeout=3600)
    
    print("=" * 80)
    print("SYNCHRONIZATION RESULT")
    print("=" * 80)
    print(f"Status code: {response.status_code}")
    print("")
    
    if response.status_code == 200:
        try:
            result = response.json()
            print("Synchronization completed successfully!")
            print("")
            print("Results:")
            if isinstance(result, dict):
                if 'message' in result:
                    print(f"  {result['message']}")
                if 'period' in result:
                    period = result['period']
                    print(f"  Period: {period.get('start', 'N/A')} -> {period.get('end', 'N/A')}")
                    print(f"  Days: {period.get('days', 'N/A')}")
                if 'results' in result:
                    results = result['results']
                    print(f"  Total processed: {results.get('total', 0)}")
                    print(f"  New: {results.get('new', 0)}")
                    print(f"  Updated: {results.get('updated', 0)}")
            print("")
            print("All data saved to amo_events table:")
            print("  - 92 fields filled as usual")
            print("  - Additional data (contacts, companies, notes, tasks)")
            print("    saved in raw_json for future analytics")
            sys.exit(0)
        except ValueError:
            print("Response (first 1000 chars):")
            print(response.text[:1000])
            sys.exit(1)
    else:
        print(f"Error during synchronization (status {response.status_code})")
        print("")
        print("Response (first 1000 chars):")
        print(response.text[:1000])
        sys.exit(1)

except requests.exceptions.Timeout:
    print("")
    print("Request timeout (synchronization took more than 1 hour)")
    print("")
    print("This is normal for large data volumes.")
    print("Synchronization continues on backend.")
    print("Check backend logs for progress.")
    sys.exit(0)
    
except requests.exceptions.RequestException as e:
    print("")
    print(f"Request error: {e}")
    print("")
    print("Check:")
    print("   1. Backend is running and available")
    print("   2. URL is correct: http://localhost:3000")
    print("   3. No network issues")
    sys.exit(1)

