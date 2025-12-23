# Обновление производительности синхронизации AmoCRM

## Что было добавлено

### 1. Параллелизм с общим лимитом 50 RPS

**Изменения:**
- Добавлен `Semaphore(concurrency=25)` для контроля параллелизма
- Глобальный `RateLimiter(50 RPS)` работает на уровне процесса
- Все запросы проходят через общий лимитер, но выполняются параллельно

**Файлы:**
- `backend/app/services/sync_utils.py` - обновлен `RateLimiter` с поддержкой `inflight_requests`
- `backend/app/services/amo_service.py` - добавлен `semaphore` и параметр `concurrency`

**Параметры:**
- `concurrency=25` - количество одновременных запросов (настраиваемо)
- `rps=50` - общий лимит запросов в секунду

**Почему 25:**
- При latency 200-500ms и лимите 50 RPS оптимально иметь 25-50 параллельных запросов
- 25 - консервативное значение, можно увеличить до 50 если сеть стабильная

### 2. Кэширование и дедупликация

**Изменения:**
- Кэш справочников (users, pipelines, groups) - сохраняется между запросами
- Кэш по `lead_id` в рамках одного прохода синхронизации
- Избегание повторных запросов для одних и тех же сущностей

**Файлы:**
- `backend/app/services/amo_service.py`:
  - `_reference_cache` - постоянный кэш справочников
  - `_lead_cache` - кэш лидов в рамках одного синка
  - Методы `get_users()`, `get_pipelines()`, `get_lead_details()` используют кэш

**Использование:**
```python
# Кэш автоматически используется
users = await amo_service.get_users()  # Первый раз - запрос к API
users = await amo_service.get_users()  # Второй раз - из кэша

# Очистка кэша лидов между синками
amo_service.clear_lead_cache()
```

### 3. SQLite: один writer с очередью

**Изменения:**
- Новый класс `SQLiteQueueWriter` - асинхронный writer с очередью
- Коммиты по таймеру (1-2 секунды) или по размеру батча (5000 операций)
- Отдельный поток записи не блокирует fetch/transform

**Файлы:**
- `backend/app/services/sqlite_utils.py`:
  - `SQLiteQueueWriter` - новый класс для асинхронной записи
  - `batch_size=5000` (увеличено с 1000)
  - `commit_interval_sec=1.0` - коммит каждую секунду если батч не заполнен

**Использование:**
```python
# В amo_events_service.py
writer = SQLiteQueueWriter(db, batch_size=5000, commit_interval_sec=1.0)
await writer.start()  # Запустить writer в фоне
await writer.add(operation)  # Добавить операцию (неблокирующе)
await writer.stop()  # Остановить и сфлушить
```

### 4. Умный retry

**Изменения:**
- Быстрый backoff: 0.2, 0.5, 1, 2, 4, 8, 16, 30 секунд (вместо экспоненциального)
- Уважение `Retry-After` для 429 ошибок
- Пересоздание HTTP клиента после N неудач
- Правильное освобождение `limiter.release()` при ошибках

**Файлы:**
- `backend/app/services/sync_utils.py` - обновлен `request_with_retry`

**Backoff стратегия:**
```python
backoff_values = [0.2, 0.5, 1.0, 2.0, 4.0, 8.0, 16.0, 30.0]
# Быстрое восстановление при transient errors
```

### 5. Pipeline: fetch → transform → write

**Изменения:**
- Fetch выполняется конкурентно (через semaphore)
- Transform легкий и не блокирует
- Write через очередь (отдельный writer)

**Файлы:**
- `backend/app/services/amo_events_service.py`:
  - `sync_events_for_period` обновлен для использования queue writer
  - Параллельный fetch через `amo_service.semaphore`

### 6. Background task для синка

**Изменения:**
- Endpoint `/amo-events/sync` по умолчанию запускает синк в фоне
- Параметр `background=false` для синхронного выполнения
- Использует `asyncio.create_task()` для неблокирующего запуска

**Файлы:**
- `backend/app/routers/amo_events.py` - обновлен endpoint `/sync`

**Использование:**
```bash
# Фоновый запуск (по умолчанию)
POST /amo-events/sync?start_date=2025-06-01&end_date=2025-12-15

# Синхронный запуск (блокирует до завершения)
POST /amo-events/sync?start_date=2025-06-01&end_date=2025-12-15&background=false
```

## Параметры для тюнинга

### Rate Limiting
```python
# В amo_service.py
concurrency=25  # Количество параллельных запросов (20-50)
rps=50.0        # Запросов в секунду (лимит AmoCRM)
```

### SQLite Writer
```python
# В amo_events_service.py
batch_size=5000           # Операций в батче (1000-10000)
commit_interval_sec=1.0   # Коммит каждые N секунд (0.5-2.0)
use_queue_writer=True     # Использовать queue writer (True/False)
```

### Retry
```python
# В sync_utils.py
max_attempts=5           # Максимум попыток (3-10)
max_backoff=30.0         # Максимальный backoff (10-60)
```

### Checkpoint
```python
# В sync_events_for_period
checkpoint_interval=100   # Сохранять checkpoint каждые N элементов (50-5000)
```

## Пример логов прогресса

```
📊 Progress: 500/1000 leads, 1200 events, 2 errors | 
  Speed: 12.5 leads/s, 30.0 ops/s | 
  API: 48.2/50.0 rps, inflight: 23 | 
  Queue: 150 ops, SQLite: 25.5 ops/s
```

**Метрики:**
- `Speed: 12.5 leads/s` - скорость обработки лидов
- `30.0 ops/s` - скорость операций записи
- `API: 48.2/50.0 rps` - фактический RPS близко к лимиту
- `inflight: 23` - количество запросов в полете
- `Queue: 150 ops` - операций в очереди на запись
- `SQLite: 25.5 ops/s` - скорость записи в БД

## Ожидаемые улучшения

### Производительность
- **Скорость синхронизации:** 5-10x быстрее благодаря параллелизму
- **Использование API:** близко к 50 RPS (максимальная эффективность)
- **Запись в БД:** 2-5x быстрее благодаря queue writer и большим батчам

### Стабильность
- **Восстановление:** быстрый retry при transient errors
- **Checkpoint:** автоматическое сохранение прогресса
- **Background task:** не блокирует веб-сервер

## Минимальные инструкции запуска

### 1. Запуск синхронизации

```bash
# Фоновый запуск (рекомендуется)
curl -X POST "http://localhost:8000/amo-events/sync?start_date=2025-06-01&end_date=2025-12-15"

# Синхронный запуск (для тестирования)
curl -X POST "http://localhost:8000/amo-events/sync?start_date=2025-06-01&end_date=2025-12-15&background=false"
```

### 2. Мониторинг прогресса

```bash
# Проверка статистики
curl "http://localhost:8000/amo-events/stats"

# Логи в консоли backend показывают прогресс каждые 100 элементов
```

### 3. Настройка параметров

Измените значения в коде:
- `backend/app/services/amo_service.py` - `concurrency`, `rps`
- `backend/app/services/amo_events_service.py` - `batch_size`, `use_queue_writer`
- `backend/app/services/sync_utils.py` - `max_attempts`, `max_backoff`

## Технические детали

### Параллелизм
- Используется `asyncio.Semaphore` для контроля параллелизма
- Глобальный `RateLimiter` гарантирует соблюдение 50 RPS
- Все запросы проходят через общий лимитер, но выполняются параллельно

### Кэширование
- Справочники кэшируются на уровне `AmoService` (persistent cache)
- Лиды кэшируются в рамках одного прохода синхронизации
- Кэш очищается между синками

### Queue Writer
- Использует `asyncio.Queue` для неблокирующей записи
- Коммиты по таймеру или по размеру батча
- Автоматический flush при остановке

### Background Task
- Использует `asyncio.create_task()` для неблокирующего запуска
- Синк продолжается даже если клиент отключился
- Логи показывают прогресс в реальном времени

## Совместимость

Все изменения обратно совместимы:
- Старые параметры работают как раньше
- Бизнес-логика не изменена
- Структура данных не изменена
- Только транспорт и запись оптимизированы

