# Исправление маппинга колонок в таблице AmoCRM

## Проблема

Данные в таблице попадали не в те колонки:
- В колонке "Источник из статистики" отображалось значение "Admins" (это группа, а не источник)
- В колонке "AMO Group" отображался ID контакта (например 39708843)
- В колонке "Контакты ID" отображался номер телефона (например +66634077420)
- В колонке "Телефоны" либо пусто, либо не то значение

## Решение

### 1. Создан сервис нормализации данных (`data_normalizer.py`)

Сервис гарантирует правильный маппинг полей:
- **"Источник из статистики"** → `lead_source` (текст источника, например "Meta Ads", "Albato")
- **"AMO Group"** → `lead_responsible_user_group` (НАЗВАНИЕ группы, например "Admins", "Phuket-N")
- **"Контакты ID"** → `contacts_id` (числовой ID контакта, например 39708843, 40826301)
- **"Телефоны"** → `contacts_phones` (телефоны с +, например +66634077420, +393331639626)

### 2. Интеграция в эндпоинты

Нормализация применена в двух эндпоинтах:
- `/amo-events` (данные из БД)
- `/amo-events/live` (live данные из AmoCRM API)

### 3. Валидация маппинга

Сервис включает валидацию, которая проверяет:
- `lead_source` не должен содержать названия групп
- `contacts_id` не должен содержать телефоны (начинающиеся с +)
- `lead_responsible_user_group` не должен содержать только цифры (ID)

## Варианты реализации (для справки)

### Вариант 1: Через pandas.DataFrame (если бы использовался pandas)

```python
# df — исходный датафрейм
columns_order = [
    "lead_source",
    "lead_responsible_user_group",
    "contacts_id",
    "contacts_phones",
    "lead_status_active",
    "lead_name",
]

df_view = df[columns_order].rename(columns={
    "lead_source": "Источник из статистики",
    "lead_responsible_user_group": "AMO Group",
    "contacts_id": "Контакты ID",
    "contacts_phones": "Телефоны",
    "lead_status_active": "lead_status_active",
    "lead_name": "lead_name",
})
```

### Вариант 2: Через список словарей (реализовано)

```python
def normalize_row(row: dict) -> dict:
    return {
        "lead_source": row.get("lead_source"),                              # Источник из статистики
        "lead_responsible_user_group": row.get("lead_responsible_user_group"),  # AMO Group
        "contacts_id": row.get("contacts_id"),                              # Контакты ID
        "contacts_phones": row.get("contacts_phones"),                      # Телефоны
        "lead_status_active": row.get("lead_status_active"),
        "lead_name": row.get("lead_name"),
    }

normalized_data = [normalize_row(row) for row in raw_data]
```

### Вариант 3: Через Dash DataTable (если бы использовался Dash)

```python
columns = [
    {"name": "Источник из статистики", "id": "lead_source"},
    {"name": "AMO Group", "id": "lead_responsible_user_group"},
    {"name": "Контакты ID", "id": "contacts_id"},
    {"name": "Телефоны", "id": "contacts_phones"},
    {"name": "Lead Status Active", "id": "lead_status_active"},
    {"name": "Lead Name", "id": "lead_name"},
]
```

## Что НЕ изменено

- Порядок колонок в таблице
- Количество колонок
- Видимые названия колонок (локализация)
- Backend логика формирования данных
- Схема БД
- Названия полей в БД
- Ключи в JSON-ответе API

## Результат

Теперь каждый заголовок колонки соответствует правильному полю данных:
- В "AMO Group" отображаются названия групп (например "Admins", "Phuket-N")
- В "Контакты ID" отображаются числовые ID контактов (например 39708843)
- В "Телефоны" отображаются телефоны с галочками и "+1"
- В "Источник из статистики" отображаются источники лидов (например "Meta Ads", "Albato")

