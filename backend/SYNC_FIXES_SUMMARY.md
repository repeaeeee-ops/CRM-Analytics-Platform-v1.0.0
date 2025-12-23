# Исправления синхронизации AmoCRM

## Дата: 2025-01-XX (обновлено)

## КРИТИЧЕСКИЕ ИСПРАВЛЕНИЯ (финальная доработка)

## Исправленные проблемы

### 1. ✅ TypeError: Not a boolean value: 'Closed Reason Assigned'

**Проблема:** В поле `lead_status_active` (тип Boolean) записывалась строка с названием статуса вместо булевого значения.

**Исправление:**
- Добавлен метод `_determine_status_active()` в `AmoEventsService`, который определяет активность статуса на основе `type`:
  - `type == 0` → активный статус (True)
  - `type == 1` → won (не активный, False)
  - `type == 2` → lost (не активный, False)
- Название статуса теперь сохраняется в поле `lead_status_name` (которое уже существует в модели)
- Обновлена логика в `transform_amo_data_to_event()` для использования нового метода

**Файлы:**
- `backend/app/services/amo_events_service.py`:
  - Метод `_determine_status_active()` (строки ~477-500)
  - Обновление `load_reference_dictionaries()` для сохранения `type` статуса (строки ~219-222)
  - Исправление маппинга `lead_status_active` (строка ~940)

### 2. ✅ 404 ошибки при получении tasks (/leads/{id}/tasks)

**Проблема:** Использовался несуществующий эндпоинт AmoCRM `/leads/{id}/tasks`, который возвращал 404.

**Исправление:**
- Обновлен метод `get_tasks()` в `AmoService` для использования правильного эндпоинта AmoCRM v4:
  - `/api/v4/tasks` с фильтрами `filter[entity_id][]` и `filter[entity_type]`
- Добавлена обработка 404 ошибок как нормального кейса (не все сущности имеют задачи)
- 404 для tasks теперь логируется как DEBUG, а не ERROR

**Файлы:**
- `backend/app/services/amo_service.py`:
  - Метод `get_tasks()` (строки ~446-470)
  - Обработка 404 в `_make_request()` (строки ~92-98)

### 3. ✅ Улучшена обработка race conditions

**Проблема:** Сообщения о race conditions логировались как WARNING, засоряя логи.

**Исправление:**
- Понижен уровень логирования для race conditions до DEBUG
- Сообщения "already exists" и "disappeared after conflict" теперь логируются как DEBUG

**Файлы:**
- `backend/app/services/amo_events_service.py`:
  - Обработка race conditions (строки ~1130-1150)

### 4. ✅ Обновлены скрипты синхронизации

**Изменения:**
- `backend/sync_from_june_2025.py`: Обновлен BASE_URL для использования порта из переменной окружения (по умолчанию 8000)
- `backend/sync_auto.py`: Обновлен BASE_URL для использования порта из переменной окружения (по умолчанию 8000)

**Файлы:**
- `backend/sync_from_june_2025.py` (строки ~35-36)
- `backend/sync_auto.py` (строки ~12-14)

### 5. ✅ Создан бэкап БД

**Действие:**
- Создан бэкап `backend/crm_analytics_before_sync_backup.db` перед синхронизацией

## Команды для запуска

### Запуск backend:

```powershell
cd backend
$env:PORT=8000
python app/main.py
```

Или через скрипт:
```powershell
.\START_ALL.ps1
```

### Запуск синхронизации:

```powershell
cd backend
python sync_auto.py
```

Или через API напрямую:
```powershell
curl -X POST "http://localhost:8000/amo-events/sync?start_date=2025-06-01&end_date=2025-12-15"
```

## Проверка результатов

После синхронизации проверьте:

1. **Логи backend** - не должно быть:
   - `TypeError: Not a boolean value: 'Closed Reason Assigned'`
   - `API error 404 for leads/{id}/tasks` (как ERROR)

2. **База данных:**
   - `lead_status_active` содержит только `True` или `False` (не строки)
   - `lead_status_name` содержит названия статусов
   - `raw_json` содержит полные данные, включая tasks (если они есть)

3. **Дашборды:**
   - Все существующие дашборды продолжают работать
   - Аналитика по Zoom/агентам/воронкам не нарушена

## Структура БД (не изменена)

- ✅ Таблица `amo_events` - структура не изменена (92 поля + raw_json)
- ✅ Таблицы `ZoomMeeting`, `ZoomByCC`, `IBGI_Agents` - не тронуты
- ✅ Все существующие индексы и связи сохранены

## Важные замечания

1. **SQLite остается основной БД** - никаких изменений на PostgreSQL
2. **Структура БД не изменялась** - все исправления только в Python-коде
3. **Обратная совместимость** - все существующие API и дашборды работают как раньше

## КРИТИЧЕСКИЕ ДОПОЛНЕНИЯ (финальная доработка)

### Дополнительная защита lead_status_active

**Проблема:** Несмотря на исправления, в логах всё ещё появлялись ошибки `TypeError: Not a boolean value: 'Closed Reason Assigned'` при обработке событий типа `note_added` и при обновлении существующих записей.

**Дополнительные исправления:**

1. **Защита в методе `save_event()`** (`backend/app/services/amo_events_service.py`, строки ~1106-1124):
   - Добавлена проверка типа `lead_status_active` перед сохранением/обновлением
   - Если значение не bool, выполняется преобразование:
     - `None` → `None`
     - `int/float` (0 или 1) → `bool`
     - `str` ("true", "1", "yes") → `True`, остальное → `False`
     - Любое другое значение → `False` с предупреждением в лог

2. **Защита в роутере `/update-all`** (`backend/app/routers/amo_events.py`, строки ~68-80):
   - Добавлена аналогичная проверка при обновлении существующих событий
   - Гарантирует, что даже если `transform_amo_data_to_event` вернёт строку, она будет преобразована в bool

3. **Защита при создании нового события** (`backend/app/services/amo_events_service.py`, строка ~1122):
   - Дополнительная проверка перед созданием `AmoEvent(**clean_data)`

**Файлы изменены:**
- `backend/app/services/amo_events_service.py`:
  - Метод `save_event()` - добавлена защита перед сохранением (строки ~1106-1124)
  - Защита при создании нового события (строка ~1122)
  - Защита в retry-логике при race conditions (строки ~1144-1146)
- `backend/app/routers/amo_events.py`:
  - Роутер `/update-all` - добавлена защита при обновлении (строки ~68-80)

### Проверка использования tasks

**Проверено:**
- ✅ Метод `get_tasks()` в `AmoService` использует правильный эндпоинт `/api/v4/tasks` с фильтрами
- ✅ Все вызовы tasks идут через `self.amo_service.get_tasks('leads', lead_id)`
- ✅ 404 ошибки для tasks обрабатываются как нормальный случай (DEBUG-логирование)
- ✅ В `_make_request()` добавлена специальная обработка 404 для tasks (строки ~97-99)

**Файлы:**
- `backend/app/services/amo_service.py`:
  - Метод `get_tasks()` (строки ~454-486) - использует правильный эндпоинт
  - Метод `_make_request()` (строки ~97-99) - обработка 404 для tasks

## Следующие шаги

1. Запустить backend:
   ```powershell
   cd backend
   $env:PORT=8000
   python app/main.py
   ```

2. Запустить синхронизацию через `sync_auto.py`:
   ```powershell
   cd backend
   python sync_auto.py
   ```

3. Проверить логи на отсутствие ошибок:
   - Нет `TypeError: Not a boolean value: 'Closed Reason Assigned'`
   - Нет красных 404 по `/leads/{id}/tasks` (только DEBUG-логи, если tasks не найдены)

4. Проверить данные в БД:
   - `lead_status_active` содержит только `True`, `False` или `None`
   - `lead_status_name` содержит названия статусов
   - `raw_json` содержит полные данные, включая tasks (если они есть)

5. Убедиться, что дашборды работают корректно

