"""
Скрипт для синхронизации данных из AmoCRM через API
Использует эндпоинт /amo-events/sync

Использование:
    python sync_via_api_simple.py
"""
import datetime
import requests
import sys

# BASE_URL для API запросов
BASE_URL = "http://localhost:3000"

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
print("Note: synchronization may take 10-30 minutes")
print("   (depends on number of leads)")
print("")

# Проверка доступности backend
print("Checking backend availability...")
try:
    health_response = requests.get(f"{BASE_URL}/health", timeout=5)
    if health_response.status_code == 200:
        print("Backend is available")
    else:
        print(f"Backend returned status {health_response.status_code}")
except requests.exceptions.RequestException as e:
    print(f"Backend is not available: {e}")
    print("")
    print("Start backend with:")
    print("   cd backend")
    print("   python app/main.py")
    print("")
    print("   Or via script:")
    print("   .\\START_ALL.ps1")
    sys.exit(1)

print("")
print("Press Enter to start synchronization or Ctrl+C to cancel...")
try:
    input()
except KeyboardInterrupt:
    print("\nCancelled by user")
    sys.exit(0)

print("")
print("=" * 80)
print("STARTING SYNCHRONIZATION")
print("=" * 80)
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
            else:
                print(f"  {result}")
        except ValueError:
            print("Response (first 1000 chars):")
            print(response.text[:1000])
    else:
        print(f"Error during synchronization (status {response.status_code})")
        print("")
        print("Response (first 1000 chars):")
        print(response.text[:1000])
        
        if response.status_code == 500:
            print("")
            print("Possible causes:")
            print("   - AmoCRM connection issues")
            print("   - Invalid access tokens")
            print("   - Error in sync code")
            print("")
            print("Check backend logs for details")

except requests.exceptions.Timeout:
    print("")
    print("Request timeout (synchronization took more than 1 hour)")
    print("")
    print("This is normal for large data volumes.")
    print("Synchronization continues on backend.")
    print("Check backend logs for progress.")
    
except requests.exceptions.RequestException as e:
    print("")
    print(f"Request error: {e}")
    print("")
    print("Check:")
    print("   1. Backend is running and available")
    print("   2. URL is correct: http://localhost:3000")
    print("   3. No network issues")

print("")
print("=" * 80)
print("Done!")
print("=" * 80)

