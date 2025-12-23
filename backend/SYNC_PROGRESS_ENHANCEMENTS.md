# Улучшения логирования прогресса синхронизации

## Выполненные изменения

### 1. Логирование прогресса каждые 30 секунд
- Добавлено автоматическое логирование метрик каждые 30 секунд (независимо от `checkpoint_interval`)
- Логируются:
  - `processed_leads` / общее количество лидов
  - `saved_events` (новые события)
  - `errors` (количество ошибок)
  - Скорость обработки (leads/s)
  - SQLite операции/сек
  - API RPS (фактический/целевой)
  - Inflight запросы
  - Размер очереди (для SQLiteQueueWriter)

### 2. Логирование счетчиков БД каждые 60 секунд
- Каждые 60 секунд выводятся текущие счетчики из БД:
  - Общее количество событий в `amo_events`
  - Количество уникальных лидов
  - Прирост событий с начала синхронизации

### 3. Обнаружение задержек (stall detection)
- Если прогресс не растет в течение 2 минут:
  - Логируется предупреждение с диагностикой (inflight, queue size)
  - Автоматически перезапускается HTTP клиент
  - Таймер задержки сбрасывается

### 4. Улучшенный progress_callback
- `progress_callback` теперь вызывается регулярно (каждые 30 секунд или каждые `checkpoint_interval` лидов)
- Передает:
  - `processed_leads`
  - `new_events`
  - `saved_events` (из статистики batch writer)
  - `errors`
  - `last_checkpoint` (ISO формат даты)

### 5. Скрипт для мониторинга
- Создан `backend/run_sync_with_monitoring.py` для удобного запуска и мониторинга синхронизации

## Файлы изменены

1. **`backend/app/services/amo_events_service.py`**:
   - Добавлен параметр `progress_callback` в `sync_events_for_period()`
   - Добавлено логирование прогресса каждые 30 секунд
   - Добавлено логирование счетчиков БД каждые 60 секунд
   - Добавлено обнаружение задержек (stall detection)
   - Улучшен `progress_callback` для регулярных обновлений

2. **`backend/check_sync_counts.py`** (уже существовал):
   - Скрипт для получения снимка состояния БД "до" и "после" синхронизации

3. **`backend/run_sync_with_monitoring.py`** (новый):
   - Скрипт для запуска синхронизации и мониторинга прогресса через API

## Как использовать

### 1. Снимок "до" синхронизации
```bash
cd backend
python check_sync_counts.py
```

### 2. Запуск синхронизации

**Вариант A: Через скрипт мониторинга (рекомендуется)**
```bash
cd backend
python run_sync_with_monitoring.py
```

**Вариант B: Через curl**
```bash
curl -X POST "http://localhost:8000/amo-events/sync?start_date=2025-06-01&end_date=2025-12-15&reset=true"
```

**Вариант C: Через Python requests**
```python
import requests
response = requests.post(
    "http://localhost:8000/amo-events/sync",
    params={
        "start_date": "2025-06-01",
        "end_date": "2025-12-15",
        "reset": "true"
    }
)
job_data = response.json()
job_id = job_data["job_id"]
print(f"Job ID: {job_id}")
```

### 3. Мониторинг прогресса

**Через API:**
```bash
curl "http://localhost:8000/amo-events/sync/status?job_id=<JOB_ID>"
```

**Через скрипт:**
Скрипт `run_sync_with_monitoring.py` автоматически мониторит прогресс каждые 30 секунд.

### 4. Снимок "после" синхронизации
```bash
cd backend
python check_sync_counts.py
```

## Пример логов во время синхронизации

```
📊 Progress: 150/500 leads, 320 events, 2 errors | Speed: 5.2 leads/s, SQLite: 45.3 ops/s | API: 48.5/50.0 rps, inflight: 18, Queue: 120 ops
📈 DB Counts: 7795 events, 2988 unique leads (growth: +320 events since sync start)
📊 Progress: 300/500 leads, 650 events, 3 errors | Speed: 5.1 leads/s, SQLite: 44.8 ops/s | API: 49.2/50.0 rps, inflight: 22, Queue: 95 ops
```

## Обнаружение задержек

Если синхронизация "застряла" (нет прогресса 2 минуты), в логах появится:
```
⚠️  STALL DETECTED: No progress for 2 minutes. processed_leads=150, inflight=25, queue_size=5000
🔄 HTTP client restarted due to stall
```

## Защита от "фейкового completed"

В роутере `backend/app/routers/amo_events.py` добавлена проверка:
- Если статус `completed`, но `total_events == 0`, устанавливается `last_error` с описанием проблемы

## Текущее состояние БД (перед синхронизацией)

- **Total Events**: 7475
- **Unique Leads**: 2838
- **Unique event_id**: 7475
- **Duplicates**: Нет
- **Checkpoint**: Нет (будет создан при синхронизации)

## Следующие шаги

1. Запустить backend: `cd backend && python app/main.py`
2. Запустить синхронизацию: `python run_sync_with_monitoring.py`
3. Дождаться завершения
4. Проверить результат: `python check_sync_counts.py`

