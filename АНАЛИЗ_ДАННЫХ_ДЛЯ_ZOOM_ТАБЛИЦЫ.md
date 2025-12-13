# 📊 АНАЛИЗ ДАННЫХ ДЛЯ ПОСТРОЕНИЯ ТАБЛИЦЫ ПО ZOOM-ВСТРЕЧАМ

**Дата анализа:** 12 января 2025  
**База данных:** `crm_analytics.db` (SQLite)  
**Основная таблица:** `amo_events` (92 поля)

---

## 1. БАЗОВЫЕ ПОЛЯ СДЕЛКИ

### 1.1. ✅ ЕСТЬ

**Уникальный идентификатор сделки (ID):**
- **Таблица:** `amo_events`
- **Поле:** `lead_id` (Integer, nullable=True, indexed)
- **Пример:** `39277509`, `40039039`, `40175411`

**Название/текст сделки:**
- **Таблица:** `amo_events`
- **Поле:** `lead_name` (String, nullable=True)
- **Пример:** `"9Nile land EN / fb_ads/12.02.25 - 9Nile land - ENG - Phuket"`, `"++ Arise Vibe Eng"`

**Ссылка на сделку в AmoCRM (URL):**
- **Таблица:** `amo_events`
- **Поле:** `lead_url` (String, nullable=True)
- **Пример:** `"https://ibgpropertyhkt.amocrm.ru/leads/detail/39277509"`

---

## 2. ПРИЗНАК `confirm zoom by cc`

### 2.1. ✅ ЕСТЬ

**Поле для определения `confirm zoom by cc`:**
- **Таблица:** `amo_events`
- **Поле:** `lead_confirmed_zoom_by_cc` (String, nullable=True)
- **Как кодируется:** Строка, значение `"true"` означает подтверждение
- **Источник:** Кастомное поле AmoCRM с ID `731295`

**Пример записи:**
```json
{
  "lead_id": 40039039,
  "lead_confirmed_zoom_by_cc": "true",
  "lead_meeting_is_scheduled": 1,
  "lead_meeting_took_place": 1,
  "lead_status_name": "Deferred demand"
}
```

**Примечание:** Если значение `null` или отсутствует — значит, Zoom не подтвержден колл-центром.

---

## 3. ИСТОРИЯ СТАТУСОВ / СОБЫТИЙ

### 3.1. ✅ ЕСТЬ (частично)

**Таблица с историей событий:**
- **Таблица:** `amo_events`
- **Ключевые поля:**
  - `lead_id` (Integer) — ID сделки
  - `event_id` (String, unique) — уникальный ID события
  - `event_created_at` (Integer) — timestamp события (Unix)
  - `event_type` (String) — тип события (например, `"lead_updated"`, `"note_added"`)
  - `lead_status_name` (String) — название статуса на момент события
  - `lead_responsible_user_name` (String) — ответственный пользователь
  - `lead_responsible_user_id` (Integer) — ID ответственного
  - `lead_responsible_user_group` (String) — группа пользователя

**Примеры записей для одной сделки:**
```json
[
  {
    "event_id": "lead_40039039_315028687_note_added",
    "event_created_at": 1762932469,
    "event_type": "lead_updated",
    "lead_status_name": "Deferred demand",
    "lead_meeting_is_scheduled": 1,
    "lead_meeting_took_place": 1,
    "lead_responsible_user_name": "Ethan Williams",
    "lead_responsible_user_group": "Phuket-En"
  },
  {
    "event_id": "lead_40039039_315318963_note_added",
    "event_created_at": 1762932469,
    "event_type": "lead_updated",
    "lead_status_name": "Deferred demand",
    "lead_meeting_is_scheduled": 1,
    "lead_meeting_took_place": 1
  }
]
```

**⚠️ ВАЖНО:** В таблице `amo_events` хранятся **события** (каждое изменение сделки создает новую запись), но для одной сделки может быть несколько записей с **одинаковым** `event_created_at`, если они были синхронизированы одновременно. Для построения истории нужно использовать поле `event_created_at` и сортировать по нему.

### 3.2. ✅ ЕСТЬ

**Статусы `meeting is scheduled` и `meeting took place`:**

**Поле для `meeting is scheduled`:**
- **Таблица:** `amo_events`
- **Поле:** `lead_meeting_is_scheduled` (Integer, default=0, nullable=True)
- **Значения:** `0` = нет, `1` = да
- **Источник:** Чекбокс AmoCRM с ID `731553`

**Поле для `meeting took place`:**
- **Таблица:** `amo_events`
- **Поле:** `lead_meeting_took_place` (Integer, default=0, nullable=True)
- **Значения:** `0` = нет, `1` = да
- **Источник:** Чекбокс AmoCRM с ID `731555`

**Примеры:**
```json
{
  "lead_id": 40039039,
  "lead_meeting_is_scheduled": 1,
  "lead_meeting_took_place": 1,
  "event_created_at": 1762932469
}
```

**Примечание:** Эти поля хранят **текущее состояние** на момент события. Чтобы найти **первое** появление `meeting_is_scheduled = 1`, нужно искать минимальный `event_created_at` для данной сделки, где это поле равно 1.

---

## 4. ОТВЕТСТВЕННЫЕ ПОЛЬЗОВАТЕЛИ И ИХ ГРУППЫ

### 4.1. ✅ ЕСТЬ

**Таблица/поля для пользователей и групп:**
- **Таблица:** `amo_events`
- **Поля:**
  - `lead_responsible_user_id` (Integer, indexed) — ID пользователя
  - `lead_responsible_user_name` (String) — имя пользователя
  - `lead_responsible_user_group` (String) — группа/отдел пользователя

**Примеры групп в базе:**
- `"Phuket-En"` — группа агентов
- `"Bali"` — группа агентов
- `"Ivan Dostoin Team"` — группа агентов (соответствует `"Иван Достоин Тим"`)
- `"Admins"` — администраторы
- `"Phuket-Ru"` — группа агентов (упоминается в документации)
- `"Call-center"` — колл-центр (вероятно, есть в данных)

**Пример записи:**
```json
{
  "lead_responsible_user_id": 12763810,
  "lead_responsible_user_name": "Ewen Dollet",
  "lead_responsible_user_group": "Ivan Dostoin Team"
}
```

**⚠️ ВАЖНО:** 
- Группы хранятся как строки в поле `lead_responsible_user_group`
- Для определения "колл-центр" vs "агенты" нужно проверять значение этого поля
- Группы агентов: `Phuket-N`, `Phuket-Ru`, `Phuket-En`, `Padthai`, `Иван Достоин Тим` (или `Ivan Dostoin Team`), `Онлайн Селлз`, `Бали` (или `Bali`)
- Если группа не входит в список агентов — вероятно, это колл-центр или другая группа

---

## 5. ДАТЫ/ВРЕМЯ СТАТУСОВ И ПЕРЕДАЧ

### 5.1. ✅ ЕСТЬ

**Для каждого события/смены статуса есть:**
- **Таблица:** `amo_events`
- **Дата/время события:**
  - `event_created_at` (Integer) — Unix timestamp события
  - `date_created` (DateTime) — дата создания записи в БД
  - `lead_updated_at` (Integer) — Unix timestamp последнего обновления сделки
- **ID ответственного пользователя:**
  - `lead_responsible_user_id` (Integer)
- **ID сделки:**
  - `lead_id` (Integer)

**Пример строки:**
```json
{
  "lead_id": 40039039,
  "event_created_at": 1762932469,
  "lead_updated_at": 1762932469,
  "lead_responsible_user_id": 12763810,
  "lead_responsible_user_name": "Ethan Williams",
  "lead_responsible_user_group": "Phuket-En"
}
```

### 5.2. ✅ ДА (с оговорками)

**Могу ли найти самую раннюю запись `meeting is scheduled` для сделки и агента?**

**ДА**, но нужно:
1. Фильтровать по `lead_id` = ID сделки
2. Фильтровать по `lead_meeting_is_scheduled = 1`
3. Фильтровать по `lead_responsible_user_group` IN (список групп агентов)
4. Сортировать по `event_created_at ASC`
5. Взять первую запись

**SQL-пример:**
```sql
SELECT * FROM amo_events
WHERE lead_id = 40039039
  AND lead_meeting_is_scheduled = 1
  AND lead_responsible_user_group IN ('Phuket-N', 'Phuket-Ru', 'Phuket-En', 'Padthai', 'Ivan Dostoin Team', 'Онлайн Селлз', 'Bali')
ORDER BY event_created_at ASC
LIMIT 1;
```

**Могу ли найти самую раннюю запись `meeting took place` для сделки?**

**ДА**, аналогично:
```sql
SELECT * FROM amo_events
WHERE lead_id = 40039039
  AND lead_meeting_took_place = 1
ORDER BY event_created_at ASC
LIMIT 1;
```

**⚠️ ВАЖНО:** Если для одной сделки несколько записей с одинаковым `event_created_at`, нужно использовать дополнительную сортировку по `id` или `date_created`.

---

## 6. ТЕКУЩИЙ СТАТУС СДЕЛКИ

### 6.1. ✅ ЕСТЬ (через последнюю запись)

**Поле текущего статуса:**
- **Таблица:** `amo_events`
- **Поле:** `lead_status_name` (String) — название статуса
- **Поле:** `lead_status_id` (Integer) — ID статуса

**⚠️ ВАЖНО:** В таблице `amo_events` хранятся **события**, а не текущее состояние сделки. Чтобы получить **текущий статус**, нужно:
1. Найти последнюю запись по `lead_id`
2. Сортировать по `lead_updated_at DESC` или `event_created_at DESC`
3. Взять значение `lead_status_name` из этой записи

**SQL-пример:**
```sql
SELECT lead_status_name, lead_status_id
FROM amo_events
WHERE lead_id = 40039039
ORDER BY lead_updated_at DESC, event_created_at DESC
LIMIT 1;
```

**Альтернатива:** Можно использовать поле `lead_updated_at` — это timestamp последнего обновления сделки в AmoCRM.

---

## 7. МЕСЯЦ И НЕДЕЛЯ

### 7.1. ✅ ЕСТЬ

**Поля даты для расчета месяца и недели:**
- **Таблица:** `amo_events`
- **Поля:**
  - `event_created_at` (Integer) — Unix timestamp события
  - `lead_updated_at` (Integer) — Unix timestamp обновления сделки
  - `date_created` (DateTime) — дата создания записи в БД

**Для расчета месяца и недели по дате передачи агенту:**
- Использовать `event_created_at` из **первой записи** с `meeting_is_scheduled = 1` для агента
- Преобразовать Unix timestamp в дату
- Вычислить месяц и номер недели

**Пример:**
- `event_created_at = 1762932469` → дата: `2025-11-12` (примерно)
- Месяц: `11` (ноябрь)
- Неделя: зависит от системы нумерации недель

**⚠️ ВАЖНО:** Нужно использовать дату **первого** `meeting_is_scheduled = 1` для агента, а не текущую дату сделки.

---

## 8. ПОЛЯ ДЛЯ ВИДА ОТЧЁТА

### 8.1. Deal ID (ID сделки)
- ✅ **ЕСТЬ**
- **Поле:** `amo_events.lead_id`
- **Тип:** Integer

### 8.2. Deal Link (ссылка на сделку)
- ✅ **ЕСТЬ**
- **Поле:** `amo_events.lead_url`
- **Тип:** String
- **Пример:** `"https://ibgpropertyhkt.amocrm.ru/leads/detail/39277509"`

### 8.3. CC Responsible (кто назначил встречу / confirm zoom)
- ✅ **ЕСТЬ** (частично)
- **Поле:** `amo_events.lead_cc_responsible_user` (String)
- **Логика:** Если `lead_confirmed_zoom_by_cc = "true"`, то взять значение из `lead_cc_responsible_user`
- **⚠️ ВАЖНО:** Нужно проверить, всегда ли заполняется это поле при `confirmed_zoom_by_cc = "true"`

### 8.4. Responsible Agent (первый агент на этапе `meeting is scheduled` из нужных групп)
- ✅ **ЕСТЬ**
- **Поля:** 
  - `amo_events.lead_responsible_user_name` (имя)
  - `amo_events.lead_responsible_user_id` (ID)
  - `amo_events.lead_responsible_user_group` (группа)
- **Логика:** Найти первую запись с `meeting_is_scheduled = 1`, где `lead_responsible_user_group` IN (список групп агентов)

### 8.5. Secondary Agent (остальные агенты по этой сделке на этапе `meeting is scheduled`)
- ✅ **ЕСТЬ** (частично)
- **Логика:** Найти все записи с `meeting_is_scheduled = 1` для данной сделки, исключить первого агента
- **⚠️ ВАЖНО:** Нужно определить, как объединять несколько агентов (через запятую, массив, отдельные строки)

### 8.6. Transfer DateTime (время первого `meeting is scheduled` для агента)
- ✅ **ЕСТЬ**
- **Поле:** `amo_events.event_created_at` (Integer, Unix timestamp)
- **Логика:** MIN(`event_created_at`) WHERE `lead_id` = X AND `meeting_is_scheduled = 1` AND группа агента

### 8.7. Meeting Took Place (флаг 0/1 по наличию `meeting took place`)
- ✅ **ЕСТЬ**
- **Поле:** `amo_events.lead_meeting_took_place` (Integer: 0 или 1)
- **Логика:** MAX(`lead_meeting_took_place`) для сделки (если хотя бы раз было = 1, то флаг = 1)

### 8.8. Meeting DateTime (дата/время `meeting took place`)
- ✅ **ЕСТЬ**
- **Поле:** `amo_events.event_created_at` (Integer, Unix timestamp)
- **Логика:** MIN(`event_created_at`) WHERE `lead_id` = X AND `meeting_took_place = 1`

### 8.9. Agent Group (группа агента: Phuket-N, Phuket-Ru, и т.п.)
- ✅ **ЕСТЬ**
- **Поле:** `amo_events.lead_responsible_user_group` (String)
- **Примеры:** `"Phuket-En"`, `"Bali"`, `"Ivan Dostoin Team"`

### 8.10. CRM Status (текущий статус сделки)
- ✅ **ЕСТЬ**
- **Поле:** `amo_events.lead_status_name` (String)
- **Логика:** Взять из последней записи по `lead_id` (ORDER BY `lead_updated_at DESC`)

### 8.11. Month (месяц по дате передачи агенту)
- ✅ **ЕСТЬ** (вычисляемое)
- **Источник:** `event_created_at` из первой записи `meeting_is_scheduled = 1`
- **Логика:** Преобразовать Unix timestamp → дата → месяц

### 8.12. Week (неделя по дате передачи агенту)
- ✅ **ЕСТЬ** (вычисляемое)
- **Источник:** `event_created_at` из первой записи `meeting_is_scheduled = 1`
- **Логика:** Преобразовать Unix timestamp → дата → номер недели (ISO 8601 или календарная)

---

## 9. ОБЩИЙ ВЫВОД

### ✅ **ДА, у тебя есть все данные, чтобы построить таблицу, как хочет руководитель**

**Что ЕСТЬ:**
1. ✅ Уникальный ID сделки (`lead_id`)
2. ✅ Ссылка на сделку (`lead_url`)
3. ✅ Поле `confirm zoom by cc` (`lead_confirmed_zoom_by_cc`)
4. ✅ Поля `meeting is scheduled` и `meeting took place` (`lead_meeting_is_scheduled`, `lead_meeting_took_place`)
5. ✅ История событий (через таблицу `amo_events` с множественными записями по `lead_id`)
6. ✅ Группы пользователей (`lead_responsible_user_group`)
7. ✅ Даты/время событий (`event_created_at`, `lead_updated_at`)
8. ✅ Ответственные пользователи (ID, имя, группа)
9. ✅ Текущий статус сделки (через последнюю запись)

**Что нужно УЧЕСТЬ:**
1. ⚠️ Таблица `amo_events` хранит **события**, а не текущее состояние. Для получения текущего статуса нужно брать последнюю запись.
2. ⚠️ Для одной сделки может быть несколько записей с одинаковым `event_created_at`. Нужна дополнительная сортировка.
3. ⚠️ Поле `lead_cc_responsible_user` может быть не всегда заполнено. Нужно проверить логику заполнения.
4. ⚠️ Для "Secondary Agent" нужно определить формат вывода (строка через запятую или отдельные записи).
5. ⚠️ Группы пользователей хранятся как строки. Нужно нормализовать названия (например, `"Ivan Dostoin Team"` vs `"Иван Достоин Тим"`).

**Рекомендации:**
1. Создать SQL-запрос или Python-скрипт для агрегации данных из `amo_events`
2. Группировать по `lead_id` и находить первую/последнюю запись по `event_created_at`
3. Фильтровать по группам агентов для определения "Responsible Agent"
4. Использовать `lead_confirmed_zoom_by_cc = "true"` для фильтрации сделок с подтвержденным Zoom
5. Вычислять месяц и неделю на основе `event_created_at` из первой записи `meeting_is_scheduled = 1`

---

**Итог:** Все необходимые данные присутствуют в базе. Можно построить таблицу по Zoom-встречам, используя агрегацию и фильтрацию записей из таблицы `amo_events`.

