# Оптимизация синхронизации AmoCRM → SQLite

## Обзор

Реализованы оптимизации для ускорения и стабилизации синхронизации данных из AmoCRM в локальную SQLite базу данных.

## Основные улучшения

### 1. Rate Limiting (50 RPS)
- Глобальный rate limiter на 50 запросов в секунду (лимит AmoCRM)
- Потокобезопасный, работает корректно при многопоточности
- Автоматическое соблюдение лимита для всех запросов к AmoCRM

### 2. Retry механизм
- Экспоненциальный backoff с jitter
- Retry для: 429, 500, 502, 503, 504, Timeout, ConnectionError
- Учитывает заголовок `Retry-After` от AmoCRM
- Не ретраит 4xx ошибки (кроме 429)
- Максимальное время ожидания: 60 секунд

### 3. SQLite оптимизации
- **PRAGMA настройки для синка:**
  - `journal_mode=WAL` - Write-Ahead Logging для лучшей конкурентности
  - `synchronous=NORMAL` - быстрее чем FULL, но безопасно
  - `temp_store=MEMORY` - временные таблицы в памяти
  - `cache_size=-64000` - 64MB кэш
- **Батчинг коммитов:**
  - Коммиты каждые 1000 операций (настраиваемо)
  - Автоматический flush при завершении
  - Rollback при ошибках с сохранением checkpoint

### 4. Checkpoint система
- Таблица `sync_state` для отслеживания прогресса
- Автоматическое сохранение checkpoint каждые N элементов
- Возобновление синхронизации после падения/перезапуска
- Опция сброса checkpoint через параметр `reset=true`

### 5. Логирование прогресса
- Каждые 100 элементов:
  - Количество обработанных лидов/событий
  - Скорость обработки (элементов/сек)
  - Количество ошибок/ретраев
  - Текущий checkpoint
  - Статистика rate limiter (фактический RPS)

## Использование

### Запуск синхронизации

```bash
# Обычная синхронизация (с checkpoint)
POST /amo-events/sync?start_date=2025-06-01&end_date=2025-12-15

# Сброс checkpoint и начало заново
POST /amo-events/sync?start_date=2025-06-01&end_date=2025-12-15&reset=true
```

### Проверка используемой БД

```python
from app.services.sync_utils import get_db_path
print(f"Database path: {get_db_path()}")
```

### Настройка параметров

Параметры можно настроить через переменные окружения или изменить в коде:

- **RPS (Rate Limiter):** `RateLimiter(rps=50.0)` в `amo_events_service.py`
- **Batch size:** `batch_size=1000` в конструкторе `AmoEventsService`
- **Checkpoint interval:** `checkpoint_interval=100` в `sync_events_for_period`
- **Max retries:** `max_attempts=5` в `request_with_retry`
- **Timeouts:** `base_timeout=(5, 30)` - (connect, read) в секундах

## Структура файлов

### Новые модули

1. **`backend/app/services/sync_utils.py`**
   - `RateLimiter` - rate limiting для API запросов
   - `request_with_retry` - обертка для HTTP запросов с retry логикой
   - `get_db_path()` - утилита для получения пути к БД

2. **`backend/app/services/sqlite_utils.py`**
   - `SQLiteBatchWriter` - батчинг операций записи
   - `optimize_sqlite_for_sync()` - PRAGMA оптимизации
   - `reset_sqlite_to_safe()` - возврат к безопасным настройкам
   - `get_sqlite_stats()` - статистика БД

3. **`backend/app/models/sync_state.py`**
   - Модель `SyncState` для checkpoint системы

### Измененные файлы

1. **`backend/app/services/amo_service.py`**
   - Интеграция `RateLimiter` и `request_with_retry`
   - Общий `httpx.AsyncClient` для переиспользования соединений
   - Удалены старые `asyncio.sleep()` для rate limiting

2. **`backend/app/services/amo_events_service.py`**
   - Интеграция `SQLiteBatchWriter` для батчинга
   - Добавлена checkpoint система
   - PRAGMA оптимизации перед/после синка
   - Улучшенное логирование прогресса

3. **`backend/app/routers/amo_events.py`**
   - Глобальный `RateLimiter` для всех запросов
   - Параметр `reset` для сброса checkpoint

4. **`backend/app/database.py`**
   - Добавлена модель `sync_state` в `init_db()`

## Мониторинг

### Логи прогресса

Во время синхронизации каждые 100 элементов выводятся логи:

```
📊 Progress: 500/1000 leads, 1200 events, 2 errors | 
  Speed: 12.5 leads/s, 30.0 ops/s | 
  API: 48.2/50.0 rps
```

### Статистика Rate Limiter

```python
stats = amo_service.rate_limiter.get_stats()
# {
#   'total_requests': 5000,
#   'elapsed_seconds': 100.0,
#   'actual_rps': 50.0,
#   'target_rps': 50.0
# }
```

### Статистика Batch Writer

```python
stats = batch_writer.get_stats()
# {
#   'total_committed': 2000,
#   'pending_operations': 500,
#   'elapsed_seconds': 60.0,
#   'operations_per_second': 33.3,
#   'batch_size': 1000
# }
```

## Безопасность

- **PRAGMA настройки:** применяются только во время синка, затем возвращаются к безопасным значениям
- **Checkpoint:** автоматически сохраняется, позволяет возобновить после падения
- **Rollback:** при ошибках выполняется rollback с сохранением checkpoint
- **Rate limiting:** предотвращает превышение лимитов AmoCRM

## Производительность

### Ожидаемые улучшения

- **Скорость записи:** 2-5x быстрее благодаря батчингу
- **Стабильность:** автоматическое восстановление после временных ошибок
- **Использование API:** максимальное использование лимита 50 RPS
- **Память:** оптимизированное использование через батчинг

### Рекомендации

- Для больших синхронизаций (>10k лидов) используйте checkpoint систему
- При падении процесса просто перезапустите синхронизацию - она продолжит с checkpoint
- Для полной пересинхронизации используйте `reset=true`

## Troubleshooting

### Проблема: Синхронизация медленная

**Решение:** Проверьте:
- Статистику rate limiter (должен быть близок к 50 RPS)
- Размер батча (увеличьте до 2000 если памяти достаточно)
- PRAGMA настройки (должны применяться автоматически)

### Проблема: Ошибки 429 (Rate Limit)

**Решение:** Rate limiter должен автоматически обрабатывать. Если проблема сохраняется:
- Уменьшите RPS до 45
- Проверьте, нет ли других процессов, использующих тот же аккаунт AmoCRM

### Проблема: Синхронизация не возобновляется

**Решение:** 
- Проверьте таблицу `sync_state` в БД
- Используйте `reset=true` для начала заново
- Проверьте логи на наличие ошибок

## Технические детали

### Rate Limiter

Использует `asyncio.Lock` для потокобезопасности. Минимальный интервал между запросами = 1.0 / RPS.

### Retry логика

- Экспоненциальный backoff: `min(2^attempt + random(0,1), max_backoff)`
- Учитывает `Retry-After` заголовок от AmoCRM
- Максимум 5 попыток по умолчанию

### Батчинг

- Операции накапливаются в памяти
- Коммит выполняется при достижении `batch_size` или при `flush()`
- При ошибке - rollback всего батча

### Checkpoint

- Сохраняется в таблице `sync_state`
- Ключ: `sync_name` (уникальный идентификатор синка)
- Значения: `last_updated_at` (дата последнего обработанного элемента)
- Обновляется каждые `checkpoint_interval` элементов

