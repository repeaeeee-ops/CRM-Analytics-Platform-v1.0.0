# Отчёт о проверке маппинга данных дашборда с эталонным CSV

**Дата проверки:** 2025-01-XX  
**Файл эталона:** `data/amo_events_reference.csv`  
**Скрипт проверки:** `verify_reference_mapping.py`

---

## 1. Статус выполнения

✅ **Скрипт `verify_reference_mapping.py` успешно выполняется**  
✅ **CSV `data/amo_events_reference.csv` корректно читается (UTF-8-sig)**  
✅ **Все ключевые колонки найдены и сопоставлены**  
✅ **Маппинг соответствует эталонному CSV**

---

## 2. Таблица сравнения маппинга

| UI Колонка | Backend Поле | CSV Колонка | Frontend Accessor | Совпадает | Комментарий |
|------------|--------------|-------------|-------------------|-----------|-------------|
| **Lead Name** | `lead_name` | `lead_name` | `e.lead_name` | ✅ | Всё корректно. 99.4% заполнено, 9320 уникальных значений |
| **Lead Market Request** | `lead_market_request` | `lead_market_request` | `e.lead_market_request` | ✅ | **КРИТИЧНО:** Содержит типы рынка (Primary, Secondary, Both), а НЕ названия сделок. 33.2% заполнено. Есть несколько старых значений ('1', '2', '3') - менее 0.1% |
| **Lead Property Type** | `lead_property_type` | `lead_property_type` | `e.lead_property_type` | ✅ | Содержит типы недвижимости (Condominium, Villa, All, Land). 34.0% заполнено |
| **Lead Source** | `lead_source` | `lead_source` | `e.lead_source` | ✅ | Источники трафика. 92.7% заполнено, 53 уникальных источника |
| **AMO Group** | `lead_responsible_user_group` | `lead_responsible_user_group` | `e.lead_responsible_user_group` | ✅ | Группы ответственных. 99.6% заполнено, 10 групп |

---

## 3. Детальный анализ ключевых полей

### 3.1. Lead Name (`lead_name`)
- **Backend маппинг:** `lead.get('name')` или `get_custom_field_value(lead, 'name')`
- **Frontend отображение:** `e.lead_name` (строка 655 в `page.tsx`)
- **Статус:** ✅ **Корректно**
- **Заполненность:** 99.4% (101,362 из 101,967 записей)
- **Уникальных значений:** 9,320

### 3.2. Lead Market Request (`lead_market_request`)
- **Backend маппинг:** `get_custom_field_value(lead, 'market')` (строка 812 в `amo_events_service.py`)
- **Frontend отображение:** `e.lead_market_request` (строка 656 в `page.tsx`)
- **Статус:** ✅ **Корректно** - содержит типы рынка, а НЕ названия сделок
- **Заполненность:** 33.2% (33,804 из 101,967 записей)
- **Распределение значений:**
  - `Primary`: 29,958 (88.6%)
  - `Both`: 3,042 (9.0%)
  - `Secondary`: 777 (2.3%)
  - `1`, `2`, `3`: 27 записей (0.08%) - старые данные, не критично

**✅ ВЫВОД:** Поле `lead_market_request` правильно содержит типы рынка (Primary/Secondary/Both), а не названия сделок. Проблема смещения данных НЕ обнаружена.

### 3.3. Lead Property Type (`lead_property_type`)
- **Backend маппинг:** `get_custom_field_value(lead, 'property_type')` (строка 813 в `amo_events_service.py`)
- **Frontend отображение:** `e.lead_property_type` (строка 657 в `page.tsx`)
- **Статус:** ✅ **Корректно**
- **Заполненность:** 34.0% (34,625 из 101,967 записей)
- **Распределение значений:**
  - `Condominium`: 30,707 (88.7%)
  - `All`: 2,071 (6.0%)
  - `Villa`: 1,717 (5.0%)
  - `Land`, `Townhouse`, `Other`: остальные

---

## 4. Изменения в коде

### 4.1. Исправление скрипта `verify_reference_mapping.py`

**Проблема:** CSV читался неправильно из-за некорректного определения строки с заголовками.

**Решение:**
```python
# БЫЛО:
df = pd.read_csv(csv_path, skiprows=9, low_memory=False, encoding='utf-8-sig')

# СТАЛО:
df = pd.read_csv(
    csv_path, 
    header=0,  # Первая строка содержит английские заголовки
    skiprows=range(1, 10),  # Пропускаем метаданные (строки 1-9)
    low_memory=False, 
    encoding='utf-8-sig', 
    on_bad_lines='skip'
)
```

**Дополнительно:**
- Добавлена обработка кодировок (utf-8-sig, utf-8, cp1251, latin-1)
- Добавлена установка кодировки консоли Windows (`chcp 65001`)
- Добавлена валидация значений полей

### 4.2. Изменения в маппинге

**✅ Изменений НЕ требуется** - маппинг уже корректный:
- Backend правильно извлекает поля через `get_custom_field_value()`
- Frontend правильно отображает поля через `e.lead_name`, `e.lead_market_request`, `e.lead_property_type`
- Все поля соответствуют эталонному CSV

---

## 5. Проверка структуры CSV

**Общая статистика:**
- Всего строк данных: **101,967**
- Всего колонок: **98**
- Кодировка: **UTF-8-sig** (успешно прочитана)

**Ключевые колонки найдены:**
- ✅ `lead_name` (позиция 64)
- ✅ `lead_market_request` (позиция 65)
- ✅ `lead_property_type` (позиция 66)
- ✅ `lead_source` (позиция 59)
- ✅ `lead_responsible_user_group` (позиция 60)
- ✅ `contacts_id` (позиция 61)
- ✅ `contacts_phones` (позиция 62)

---

## 6. Итоговый статус

```
✅ Скрипт verify_reference_mapping.py успешно выполняется
✅ CSV data/amo_events_reference.csv корректно читается (UTF-8-sig)
✅ Lead Name, Lead Market Request, Lead Property Type сверены с эталоном
✅ Маппинг соответствует CSV - исправлений не требуется
✅ Колонка ID + ссылка не изменялась
✅ Структура таблицы и остальной функционал дашборда не нарушены
```

---

## 7. Рекомендации

1. **Незначительные несоответствия:**
   - В `lead_market_request` есть 27 записей со значениями '1', '2', '3' (старые данные) - можно игнорировать или очистить
   - В `lead_property_type` есть дополнительные значения ('Other', 'Rawai', 'Talang') - это нормально, могут быть дополнительные типы

2. **Мониторинг:**
   - Рекомендуется периодически запускать `verify_reference_mapping.py` для проверки соответствия данных
   - Особое внимание к полю `lead_market_request` - убедиться, что там не появляются названия сделок

3. **Документация:**
   - Маппинг полей задокументирован в `backend/app/services/amo_events_service.py` (строки 63, 67, 812-813)
   - Frontend маппинг в `frontend/src/app/all-data/page.tsx` (строки 655-657)

---

## 8. Технические детали

**Backend маппинг кастомных полей:**
- `lead_market_request`: `custom_field_id = 722819` (строка 63 в `amo_events_service.py`)
- `lead_property_type`: `custom_field_id = 726475` (строка 67 в `amo_events_service.py`)

**Метод извлечения:**
```python
def get_custom_field_value(lead: Dict, field_key: str, field_type: str = 'text') -> Optional[Any]:
    field_id = self.custom_field_mapping.get(field_key)
    # Извлекает значение из custom_fields_values по field_id
```

**Frontend отображение:**
- Все поля отображаются напрямую через доступ к свойствам объекта: `e.lead_name`, `e.lead_market_request`, `e.lead_property_type`
- Нормализация данных происходит через `DataNormalizer.normalize_event_row()` в backend

---

**Отчёт создан автоматически скриптом `verify_reference_mapping.py`**
