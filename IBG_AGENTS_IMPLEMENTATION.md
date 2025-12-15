# ✅ IBG Agents — Модуль рейтинга агентов

## 🎯 Задача выполнена

Создан новый модуль "IBG Agents" для отображения рейтинга агентов с карточками и метриками, **без изменения существующей логики**.

---

## 📋 Что реализовано

### 1. Backend (Python/FastAPI)

#### ✅ `backend/app/schemas/agents.py`
- `AgentMetrics` — схема метрик агента
- `AgentsResponse` — ответ API с рейтингом
- `AgentDetailResponse` — детальный профиль агента

#### ✅ `backend/app/services/agents_service.py`
- **Метрики Zoom** (из логики Zoom by CC):
  - `zoom_scheduled` — количество записей, где агент = Agent primary
  - `zoom_done` — количество с `Meeting == true`
  - `zoom_no_show` — `zoom_scheduled - zoom_done`
  - `zoom_conversion` — процент конверсии
  
- **Метрики сделок** (из amo_events):
  - `total_leads` — уникальные lead_id, где агент ответственный
  - `closed_leads` — сделки с финальным статусом (won/lost = 142/143)
  - `in_work` — сделки с нефинальным статусом
  
- **Рейтинг**: сортировка по `zoom_done` (убывание), затем по `zoom_conversion`, затем по `closed_leads`

- **Фильтры**:
  - Период: `this_month`, `last_month`, `this_week`, `custom`
  - Группа агента: фильтр по `lead_responsible_user_group`

#### ✅ `backend/app/routers/agents.py`
- `GET /agents` — получение рейтинга агентов
- `GET /agents/{agent_name}` — детальный профиль агента

#### ✅ `backend/app/main.py`
- Зарегистрирован router `agents_router`
- Добавлен endpoint в `/api` информацию

---

### 2. Frontend (Next.js/React)

#### ✅ `frontend/src/app/all-data/page.tsx`
- Добавлена кнопка **"⭐ IBG Agents"** в верхней панели
- Стиль: градиент purple-indigo, hover-эффекты, футуристичный вид
- Ссылка на `/agents`

#### ✅ `frontend/src/app/agents/page.tsx`
- **Темная тема** с градиентами (gray-900 → gray-800)
- **Карточки агентов**:
  - Рейтинг (🥇🥈🥉 или #N)
  - Группа агента (цветной badge)
  - Имя агента
  - Главная метрика: "Состоявшихся Zoom" (крупное число)
  - Сетка метрик: Запланировано, Конверсия, Закрыто, В работе
  - Hover-эффекты: scale, shadow, border glow
  
- **Фильтры**:
  - Период: Этот месяц / Прошлый месяц / Эта неделя
  - Группа: Все группы / Phuket-En / Phuket-Ru / и т.д.
  
- **Модальное окно детализации**:
  - Все метрики агента
  - Ссылка на просмотр всех сделок агента

---

## 🔒 Ограничения соблюдены

✅ **Не изменено**:
- Аналитика IBG (`/all-data`)
- Zoom by CC (`/zoom-by-cc`)
- Модель `AmoEvent`
- Существующие endpoints
- Логика загрузки данных

✅ **Используются только существующие поля**:
- `lead_id`
- `lead_responsible_user_name`
- `lead_responsible_user_group`
- `lead_status_name`
- `lead_status_id` (142/143 для финальных)
- `lead_updated_at`
- `lead_confirmed_zoom_by_cc`
- `lead_meeting_took_place`

✅ **Переиспользована логика**:
- Zoom by CC логика для определения Agent primary и Meeting
- Фильтры по группам агентов (те же, что в Zoom by CC)
- Определение финальных статусов (won/lost)

---

## 📊 Метрики

### Zoom метрики (из Zoom by CC логики):
1. **zoom_scheduled**: Количество записей в Zoom by CC, где агент = Agent primary
2. **zoom_done**: Из этих записей — сколько с `Meeting == true`
3. **zoom_no_show**: `zoom_scheduled - zoom_done`
4. **zoom_conversion**: `(zoom_done / zoom_scheduled * 100) if zoom_scheduled > 0 else 0`

### Метрики сделок (из amo_events):
1. **total_leads**: Уникальные `lead_id`, где `lead_responsible_user_name = A` за период
2. **closed_leads**: Сделки, где последнее событие имеет финальный статус (142/143) и агент = A
3. **in_work**: Сделки, где последнее событие НЕ финальный статус и агент = A

### Рейтинг:
- **Главный показатель**: `zoom_score = zoom_done`
- Сортировка: по `zoom_done` (убывание), затем по `zoom_conversion`, затем по `closed_leads`

---

## 🎨 Дизайн

- **Темная тема**: градиенты gray-900 → gray-800
- **Футуристичный стиль**: мягкие тени, аккуратные акценты цветом
- **Карточки**: hover-эффекты (scale, shadow, border glow)
- **Цветовая схема**:
  - Зеленый — успех (zoom_done, closed_leads)
  - Оранжевый/желтый — предупреждение (in_work)
  - Фиолетовый/розовый — акценты (заголовки, кнопки)
  - Группы агентов — уникальные градиенты

---

## 🚀 Использование

1. **Открыть рейтинг**: На странице "Аналитика IBG" нажать кнопку "⭐ IBG Agents"
2. **Фильтровать**: Выбрать период и/или группу агента
3. **Просмотреть детали**: Кликнуть на карточку агента
4. **Просмотреть сделки**: В модальном окне нажать "Просмотреть все сделки агента"

---

## 📝 API Endpoints

### GET `/agents`
**Параметры**:
- `period_type` (query): `this_month` | `last_month` | `this_week` | `custom`
- `start_date` (query, optional): ISO format (для custom)
- `end_date` (query, optional): ISO format (для custom)
- `group` (query, optional): Фильтр по группе агента

**Ответ**:
```json
{
  "agents": [
    {
      "agent_name": "...",
      "agent_id": ...,
      "agent_group": "...",
      "zoom_scheduled": ...,
      "zoom_done": ...,
      "zoom_no_show": ...,
      "zoom_conversion": ...,
      "total_leads": ...,
      "closed_leads": ...,
      "in_work": ...,
      "zoom_score": ...
    }
  ],
  "total_agents": ...,
  "period": { "start": "...", "end": "..." },
  "filters": { "group": "...", "period_type": "..." }
}
```

### GET `/agents/{agent_name}`
**Параметры**:
- `agent_name` (path): Имя агента
- `period_type` (query): Период
- `start_date` (query, optional): ISO format
- `end_date` (query, optional): ISO format

**Ответ**:
```json
{
  "agent": { ... },
  "deals": [ ... ],
  "zoom_meetings": [ ... ]
}
```

---

## ✅ Готово к использованию

Модуль полностью реализован и готов к использованию. Все данные берутся из существующей таблицы `amo_events`, без изменения структуры БД и логики других модулей.
