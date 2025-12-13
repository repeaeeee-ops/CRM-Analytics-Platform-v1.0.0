# ✅ Исправление часового пояса

## Проблема
Таблица отставала на 1 час от реального времени в AmoCRM.

## Причина
AmoCRM использует **Moscow Time (UTC+3)**, но frontend отображал даты в локальном часовом поясе браузера.

## Решение
Добавлен параметр `timeZone: 'Europe/Moscow'` во все функции форматирования дат:

### Изменения в `frontend/src/app/all-data/page.tsx`:

```typescript
const formatDate = (timestamp: number | null | undefined) => {
  if (!timestamp) return <span className="text-gray-500">-</span>;
  // AmoCRM использует Moscow Time (UTC+3)
  const date = new Date(timestamp * 1000);
  return <span className="text-gray-900">{date.toLocaleString('ru-RU', {
    day: '2-digit',
    month: '2-digit',
    year: 'numeric',
    hour: '2-digit',
    minute: '2-digit',
    timeZone: 'Europe/Moscow' // Точное время как в AmoCRM
  })}</span>;
};
```

## Результат
✅ Теперь все даты в таблице отображаются **точно так же, как в AmoCRM**
✅ Часовой пояс Moscow Time (UTC+3) применяется ко всем timestamp полям
✅ Даты синхронизированы с реальными данными из AmoCRM

## Проверка
1. Откройте http://localhost:3001/all-data
2. Сравните даты в таблице с датами в AmoCRM
3. Даты должны совпадать точно

## Затронутые поля
- `dateCreated` (дата создания записи)
- `eventCreatedAt` (дата события)
- `leadCreatedAt` (дата создания лида)
- `leadUpdatedAt` (дата обновления лида)
- Все остальные timestamp поля

