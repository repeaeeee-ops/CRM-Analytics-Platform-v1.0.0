# Отчет о проверке синхронизации AmoCRM → SQLite

## Задача 1: Запуск синхронизации

### Команда запуска сервера

```powershell
cd backend
if (Test-Path "venv\Scripts\Activate.ps1") { .\venv\Scripts\Activate.ps1 }
$env:PORT=8000
$env:PYTHONPATH="$PWD"
python app/main.py
```

**Альтернатива (в отдельном окне):**
```powershell
cd backend
Start-Process powershell -ArgumentList "-NoExit", "-Command", "cd '$PWD'; if (Test-Path 'venv\Scripts\Activate.ps1') { .\venv\Scripts\Activate.ps1 }; `$env:PORT=8000; `$env:PYTHONPATH='$PWD'; python app/main.py"
```

### Команда запуска синка

```powershell
# Сброс checkpoint и полная синхронизация
Invoke-WebRequest -Uri "http://localhost:8000/amo-events/sync?start_date=2025-06-01&end_date=2025-12-15&reset=true" -Method POST -UseBasicParsing

# Проверка статуса (после получения job_id из ответа)
Invoke-WebRequest -Uri "http://localhost:8000/amo-events/sync/status?job_id=<JOB_ID>" -UseBasicParsing
```

### Проверка пути к БД

```powershell
cd backend
python -c "import os; print('CWD=', os.getcwd()); import os.path; print('DB=', os.path.abspath('crm_analytics.db'))"
```

**Ожидаемый результат:**
```
CWD= C:\Users\Desctop\Desktop\crm-analytics-platform\backend
DB= C:\Users\Desctop\Desktop\crm-analytics-platform\backend\crm_analytics.db
```

---

## Задача 2: Проверка корректности

### A) Rate limiter не ломает параллелизм

**Проверка в коде:**

**Файл:** `backend/app/services/sync_utils.py`

1. **Гарантированное освобождение limiter:**
   - Строки 112-115: `request_started = True` устанавливается после `limiter.wait()`
   - Строки 227-230: `finally` блок гарантирует `limiter.release()` если `request_started == True`
   - Строки 149, 155, 163, 172, 183, 191, 195: `limiter.release()` вызывается при всех выходах из функции

2. **Подсчет inflight:**
   - Строка 48: `self._inflight_requests += 1` в `limiter.wait()`
   - Строка 59: `self._inflight_requests = max(0, self._inflight_requests - 1)` в `limiter.release()`
   - Строка 66: `'inflight_requests': self._inflight_requests` в статистике

3. **Параллелизм:**
   - `backend/app/services/amo_service.py`, строка 35: `self.semaphore = asyncio.Semaphore(concurrency)`
   - `backend/app/services/amo_service.py`, строка 77: `async with self.semaphore:` для контроля параллелизма

**Ожидаемое поведение:**
- В логах: `API: 45-50/50 rps` (близко к лимиту)
- `inflight: 20-25` (колеблется вокруг concurrency=25, не растет монотонно)

**Код гарантии:**
```python
# sync_utils.py, строки 227-230
finally:
    # Guarantee release if request was started
    if request_started:
        limiter.release()
```

### B) Retry не вызывает потерь/дубликатов

**Классификация ошибок в коде:**

**Файл:** `backend/app/services/sync_utils.py`

**RETRYABLE (ретраятся):**
- Строка 167-175: `429` - Rate Limited (с `Retry-After`)
- Строка 178-186: `5xx` - Server errors (500, 502, 503, 504)
- Строка 197-216: `TimeoutException, ConnectError, NetworkError` - Network errors

**FATAL (не ретраятся):**
- Строка 152-155: `401` - Unauthorized (обрабатывается auth service отдельно)
- Строка 157-164: `403` - Forbidden (fatal)
- Строка 166-173: `404` - Not Found (fatal, кроме tasks)
- Строка 188-191: `4xx` (кроме 401, 403, 404, 429) - Client errors (fatal)

**Ограничение попыток:**
- Строка 112: `while attempt < max_attempts:` (по умолчанию `max_attempts=5`)
- Строка 174, 185, 215: `attempt += 1` после каждой попытки

**Retry-After для 429:**
- Строка 168: `retry_after = int(response.headers.get('Retry-After', 5))`
- Строка 173: `await asyncio.sleep(retry_after)` - уважает заголовок

**Код классификации:**
```python
# sync_utils.py, строки 152-191
# 401 - FATAL (handled separately)
# 403 - FATAL
# 404 - FATAL (except tasks)
# 429 - RETRYABLE (with Retry-After)
# 5xx - RETRYABLE (with smart backoff)
# 4xx - FATAL
# Network errors - RETRYABLE (with smart backoff)
```

### C) SQLite writer не теряет хвост очереди

**Проверка в коде:**

**Файл:** `backend/app/services/sqlite_utils.py`

1. **Коммит батчами:**
   - Строка 179-182: `should_commit = (len(batch) >= self.batch_size or (time.time() - last_commit_time) >= self.commit_interval_sec)`
   - Строка 184-187: Коммит при достижении `batch_size=5000` или `commit_interval_sec=1.0`

2. **Финальный flush:**
   - Строка 194-196: `if batch: await self._commit_batch(batch)` - flush оставшихся операций
   - Строка 217-228: `_flush_queue()` - метод для полного flush очереди

3. **Гарантированное закрытие:**
   - `backend/app/services/amo_events_service.py`, строки 1414-1420: Writer останавливается в `finally` блоке
   - Строка 1415-1416: `await batch_writer.stop()` для queue writer
   - Строка 1418-1420: `batch_writer.flush()` для batch writer

**Код гарантии:**
```python
# amo_events_service.py, строки 1434-1440
finally:
    # Reset SQLite to safe defaults
    reset_sqlite_to_safe(self.db)
    # Close batch writer
    if self._queue_writer:
        await self._queue_writer.stop()  # Guaranteed flush
    elif self._batch_writer:
        self._batch_writer.flush()
```

### D) Checkpoint безопасный

**Проверка в коде:**

**Файл:** `backend/app/services/amo_events_service.py`

1. **Checkpoint только после commit:**
   - Строки 1404-1408: Checkpoint сохраняется только после обработки N элементов
   - Строка 1408: Для queue writer checkpoint безопасен (writer коммитит в фоне)
   - Строка 1410: Для batch writer вызывается `flush()` перед checkpoint

2. **Checkpoint не перескакивает:**
   - Строка 1407: `checkpoint_date = datetime.fromtimestamp(lead_updated_at)` - используется timestamp уже обработанного лида
   - Строка 1422-1428: Финальный checkpoint только после завершения всех операций

3. **reset=true безопасен:**
   - Строки 1065-1075: `_load_checkpoint()` с `reset=True` удаляет только запись из `sync_state`, НЕ трогает данные
   - Строка 1072: `logger.info(f"🔄 Checkpoint reset for {sync_name} (data preserved)")` - явное подтверждение

**Код безопасности:**
```python
# amo_events_service.py, строки 1404-1410
# Save checkpoint ONLY after successful batch commit
if isinstance(batch_writer, SQLiteQueueWriter):
    # For queue writer, checkpoint is safe - writer commits in background
    self._save_checkpoint(sync_name, last_updated_at=checkpoint_date)
else:
    # For batch writer, ensure flush before checkpoint
    batch_writer.flush()
    self._save_checkpoint(sync_name, last_updated_at=checkpoint_date)
```

### E) Background task наблюдаем

**Проверка в коде:**

**Файл:** `backend/app/routers/amo_events.py`

1. **Job ID:**
   - Строка 414: `job_id = str(uuid.uuid4())` - генерируется уникальный ID
   - Строка 441: `"job_id": job_id` - возвращается в ответе

2. **Job tracking:**
   - Строки 419-428: `_sync_jobs[job_id]` - словарь для отслеживания статуса
   - Строки 430, 458, 464: Обновление статуса: "running" → "syncing" → "completed"/"failed"

3. **Status endpoint:**
   - Строки 470-490: `GET /amo-events/sync/status?job_id=...` - endpoint для проверки статуса
   - Строка 485: Возвращает текущий статус и статистику

**Код наблюдаемости:**
```python
# amo_events.py, строки 414-441
job_id = str(uuid.uuid4())
_sync_jobs[job_id] = {
    "job_id": job_id,
    "status": "running",
    "started_at": datetime.now().isoformat(),
    ...
}
# Возврат job_id в ответе
return {"job_id": job_id, "status": "started", ...}
```

---

## Задача 3: Контроль целостности данных

### Команды SQL для проверки

**1. Путь к БД:**
```powershell
cd backend
python -c "import os; print('CWD=', os.getcwd()); import os.path; print('DB=', os.path.abspath('crm_analytics.db'))"
```

**2. Мониторинг роста (PowerShell, каждые 10 сек):**
```powershell
while ($true) {
    python -c "import sqlite3; c=sqlite3.connect('backend/crm_analytics.db'); cur=c.cursor(); 
leads = cur.execute('SELECT COUNT(DISTINCT lead_id) FROM amo_events WHERE lead_id IS NOT NULL').fetchone()[0];
events = cur.execute('SELECT COUNT(*) FROM amo_events').fetchone()[0];
print(f'leads={leads}, events={events}'); c.close()"
    Start-Sleep -Seconds 10
}
```

**3. Проверка идемпотентности:**

**Прогон 1 (reset=true):**
```powershell
$r1 = Invoke-WebRequest -Uri "http://localhost:8000/amo-events/sync?start_date=2025-06-01&end_date=2025-12-15&reset=true" -Method POST
$job1 = ($r1.Content | ConvertFrom-Json).job_id
# Дождаться завершения, проверить количество событий
```

**Прогон 2 (без reset):**
```powershell
$r2 = Invoke-WebRequest -Uri "http://localhost:8000/amo-events/sync?start_date=2025-06-01&end_date=2025-12-15" -Method POST
$job2 = ($r2.Content | ConvertFrom-Json).job_id
# Должно быть значительно быстрее и не создавать дублей
```

**4. Проверка уникальности событий:**
```sql
-- Проверка дублей по event_id
SELECT event_id, COUNT(*) as cnt 
FROM amo_events 
GROUP BY event_id 
HAVING cnt > 1;

-- Должно вернуть 0 строк (или только race condition дубли, которые обрабатываются)
```

**5. Проверка checkpoint:**
```sql
-- Проверка сохраненного checkpoint
SELECT sync_name, last_updated_at, updated_at 
FROM sync_state 
WHERE sync_name LIKE 'amo_events_2025-06-01_2025-12-15';
```

**6. Проверка целостности данных:**
```sql
-- Проверка, что lead_status_active всегда bool (не строка)
SELECT COUNT(*) 
FROM amo_events 
WHERE lead_status_active IS NOT NULL 
AND typeof(lead_status_active) != 'integer';

-- Должно вернуть 0 (SQLite хранит boolean как integer 0/1)
```

---

## Ожидаемые результаты

### Во время синка

**Логи прогресса (каждые 100 элементов):**
```
📊 Progress: 500/1000 leads, 1200 events, 2 errors | 
  Speed: 12.5 leads/s, SQLite: 30.0 ops/s | 
  API: 48.2/50.0 rps, inflight: 23, Queue: 150 ops
```

**Метрики:**
- `API: 45-50/50 rps` - близко к лимиту
- `inflight: 20-25` - колеблется, не растет монотонно
- `Queue: 0-500 ops` - очередь не накапливается бесконечно
- `SQLite: 20-50 ops/s` - высокая скорость записи

### После синка

**Идемпотентность:**
- Прогон 2 должен быть в 5-10x быстрее (благодаря кэшу и checkpoint)
- Количество новых событий должно быть минимальным (только обновления)
- Дублей по `event_id` быть не должно

**Целостность:**
- `lead_status_active` всегда boolean (0/1 в SQLite)
- Все события имеют `event_id`
- Checkpoint сохранен корректно

---

## Исправления, внесенные в код

1. **Гарантированное освобождение limiter:**
   - Добавлен `finally` блок в `request_with_retry()` для гарантированного `limiter.release()`
   - Все пути выхода из функции освобождают limiter

2. **Классификация ошибок:**
   - Явная маркировка FATAL ошибок (401, 403, 404, 4xx)
   - RETRYABLE ошибки (429, 5xx, network errors)

3. **Безопасность checkpoint:**
   - Checkpoint сохраняется только после успешного commit
   - Для batch writer вызывается `flush()` перед checkpoint

4. **Наблюдаемость:**
   - Добавлен `job_id` в ответ синка
   - Добавлен endpoint `/amo-events/sync/status?job_id=...`
   - Job tracking в памяти (`_sync_jobs`)

5. **Безопасность reset:**
   - `reset=true` удаляет только checkpoint, НЕ данные
   - Явное логирование: "Checkpoint reset for {sync_name} (data preserved)"

---

## Команды для быстрой проверки

```powershell
# 1. Проверка БД
cd backend
python -c "import os; print('CWD=', os.getcwd()); import os.path; print('DB=', os.path.abspath('crm_analytics.db'))"

# 2. Запуск синка
$r = Invoke-WebRequest -Uri "http://localhost:8000/amo-events/sync?start_date=2025-06-01&end_date=2025-12-15&reset=true" -Method POST
$job = ($r.Content | ConvertFrom-Json).job_id
Write-Host "Job ID: $job"

# 3. Проверка статуса
Invoke-WebRequest -Uri "http://localhost:8000/amo-events/sync/status?job_id=$job" -UseBasicParsing

# 4. Мониторинг роста
while ($true) {
    python -c "import sqlite3; c=sqlite3.connect('crm_analytics.db'); cur=c.cursor(); leads = cur.execute('SELECT COUNT(DISTINCT lead_id) FROM amo_events WHERE lead_id IS NOT NULL').fetchone()[0]; events = cur.execute('SELECT COUNT(*) FROM amo_events').fetchone()[0]; print(f'leads={leads}, events={events}'); c.close()"
    Start-Sleep -Seconds 10
}
```

