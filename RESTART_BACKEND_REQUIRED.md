# ⚠️ Требуется перезапуск backend

## Проблема

Backend все еще работает со старым кодом, где лимит ограничен 200. После изменений необходимо **перезапустить backend сервер**.

## Решение

### 1. Остановить текущий backend процесс

Найдите процесс, который запускает backend (обычно `uvicorn` или `python -m uvicorn`), и остановите его.

### 2. Перезапустить backend

```bash
cd backend
python -m uvicorn app.main:app --reload --port 8000
```

Или если используете другой способ запуска:
```bash
cd backend
uvicorn app.main:app --reload --port 8000
```

### 3. Проверить, что изменения применены

После перезапуска проверьте:
```bash
# Должно работать с limit=1200
curl "http://localhost:8000/amo-events?limit=1200"
```

Если получаете ошибку `"Input should be less than or equal to 200"`, значит backend еще не перезапущен.

## Изменения, которые требуют перезапуска

1. ✅ `backend/app/services/amo_service.py` - метод `get_last_1200_leads()`
2. ✅ `backend/app/routers/amo_events.py` - лимиты изменены с 200 на 1200
3. ✅ `frontend/src/app/all-data/page.tsx` - запрос с limit=1200

## После перезапуска

1. Откройте `/all-data` - должно отображаться до 1200 записей
2. Проверьте консоль браузера - не должно быть ошибок валидации
3. Проверьте, что данные загружаются корректно
