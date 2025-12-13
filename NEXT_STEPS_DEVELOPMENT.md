# 🚀 Следующие шаги: Новая функциональность

## После проверки корректности данных

Когда убедитесь что данные правильные, можно внедрять новые функции.

---

## 💡 Идеи для новой функциональности

### 1. Расширенные фильтры

**Что добавить:**
- Фильтр по датам (выбор диапазона)
- Фильтр по ответственному
- Фильтр по воронке/статусу
- Фильтр по источнику
- Фильтр по рынку
- Множественный выбор

**Где:**
`frontend/src/app/all-data/page.tsx`

**Пример кода:**
```typescript
const [filters, setFilters] = useState({
  startDate: '',
  endDate: '',
  responsible: '',
  status: '',
  market: ''
});

// В useEffect:
const query = new URLSearchParams(filters);
fetch(`http://localhost:3000/amo-events?${query}`)
```

---

### 2. Экспорт в Excel

**Что добавить:**
- Кнопка "Экспорт в Excel"
- Выбор полей для экспорта
- Сохранение фильтров

**Backend endpoint:**
```typescript
// backend/src/modules/amo-events/amo-events.controller.ts
@Get('export')
async exportToExcel(@Query() filters) {
  const events = await this.service.getEvents(filters);
  // Конвертация в Excel
  return excel;
}
```

**Frontend:**
```typescript
<button onClick={async () => {
  const response = await fetch('/amo-events/export');
  const blob = await response.blob();
  // Скачать файл
}}>
  📥 Экспорт в Excel
</button>
```

---

### 3. Продвинутая аналитика

**Что добавить:**
- Графики по менеджерам
- Conversion funnel по времени
- Heatmap по часам/дням
- Тренды по источникам

**Новая страница:**
`frontend/src/app/advanced-analytics/page.tsx`

**Backend:**
```typescript
@Get('analytics/trends')
async getTrends(@Query() params) {
  // Агрегация данных
  return trends;
}
```

---

### 4. Real-time обновления

**Что добавить:**
- WebSocket подключение
- Автообновление каждые 30 сек
- Уведомления о новых сделках

**Backend (Socket.IO):**
```bash
npm install @nestjs/websockets socket.io
```

```typescript
@WebSocketGateway()
export class EventsGateway {
  @SubscribeMessage('subscribe')
  handleSubscribe(client: Socket) {
    // Отправка обновлений
  }
}
```

**Frontend:**
```typescript
useEffect(() => {
  const socket = io('http://localhost:3000');
  socket.on('newEvent', (event) => {
    setEvents(prev => [event, ...prev]);
  });
}, []);
```

---

### 5. Дашборд с виджетами

**Что добавить:**
- Перетаскиваемые виджеты
- Настройка дашборда
- Сохранение конфигурации

**Библиотека:**
```bash
npm install react-grid-layout
```

**Виджеты:**
- KPI карточки
- Графики
- Таблицы топов
- Воронка
- Календарь событий

---

### 6. Система уведомлений

**Что добавить:**
- Email уведомления
- Telegram бот
- Push notifications
- Настройка триггеров

**Backend:**
```bash
npm install nodemailer
npm install node-telegram-bot-api
```

**Триггеры:**
- Новая сделка
- Смена статуса
- Депозит
- Задержка в обработке

---

### 7. AI Insights

**Что добавить:**
- Предсказание конверсии
- Рекомендации по менеджерам
- Аномалии в данных
- Автоматические отчеты

**Backend:**
```bash
npm install openai
```

**Функции:**
```typescript
async predictConversion(leadId: number) {
  // ML модель или OpenAI API
  return probability;
}
```

---

### 8. Управление правами

**Что добавить:**
- Роли (admin, manager, viewer)
- Права на просмотр данных
- Логи действий

**Backend:**
```typescript
@UseGuards(RolesGuard)
@Roles('admin')
@Get('sensitive-data')
async getSensitiveData() {}
```

---

### 9. Мобильное приложение

**Что добавить:**
- PWA (Progressive Web App)
- Responsive design улучшения
- Оффлайн режим

**Frontend:**
```typescript
// next.config.js
const withPWA = require('next-pwa');

module.exports = withPWA({
  pwa: {
    dest: 'public',
    register: true
  }
});
```

---

### 10. Интеграции

**Что добавить:**
- Google Analytics
- Yandex Metrika
- Facebook Pixel
- WhatsApp Business API

---

## 📋 Приоритизация функций

### Высокий приоритет (сделать первым)

1. **Расширенные фильтры** - критично для работы
2. **Экспорт в Excel** - часто нужно
3. **Автообновление данных** - удобство

### Средний приоритет

4. **Дашборд с виджетами** - для руководителей
5. **Продвинутая аналитика** - для аналитиков
6. **Система уведомлений** - для оперативности

### Низкий приоритет (можно позже)

7. **AI Insights** - nice to have
8. **Мобильное приложение** - если нужно
9. **Управление правами** - для больших команд
10. **Интеграции** - по необходимости

---

## 🎯 План разработки

### Неделя 1: Фильтры и экспорт

**День 1-2: Расширенные фильтры**
```typescript
// Создать компонент
frontend/src/components/AdvancedFilters.tsx

// Добавить на страницу
frontend/src/app/all-data/page.tsx

// Backend: добавить параметры
backend/src/modules/amo-events/amo-events.controller.ts
```

**День 3-4: Экспорт в Excel**
```bash
# Установить библиотеку
cd backend
npm install exceljs

# Создать endpoint
backend/src/modules/amo-events/amo-events.controller.ts
```

**День 5: Тестирование**

---

### Неделя 2: Автообновление и дашборд

**День 1-2: Автообновление**
```typescript
// Polling каждые 30 секунд
setInterval(() => {
  fetchNewEvents();
}, 30000);
```

**День 3-5: Дашборд виджеты**
```bash
npm install react-grid-layout
```

---

### Неделя 3: Аналитика

**День 1-3: Графики**
```bash
npm install recharts
```

**День 4-5: Отчеты**
```typescript
// PDF генерация
npm install pdfmake
```

---

## 💻 Готовые примеры кода

### Фильтры (Frontend)

```typescript
// frontend/src/components/AdvancedFilters.tsx
'use client';

import { useState } from 'react';

export default function AdvancedFilters({ onFilter }) {
  const [filters, setFilters] = useState({
    startDate: '',
    endDate: '',
    responsible: '',
    status: '',
    market: ''
  });

  const handleApply = () => {
    onFilter(filters);
  };

  return (
    <div className="bg-white p-4 rounded shadow">
      <div className="grid grid-cols-5 gap-4">
        <input
          type="date"
          value={filters.startDate}
          onChange={e => setFilters({...filters, startDate: e.target.value})}
          className="border rounded px-3 py-2"
          placeholder="От"
        />
        <input
          type="date"
          value={filters.endDate}
          onChange={e => setFilters({...filters, endDate: e.target.value})}
          className="border rounded px-3 py-2"
          placeholder="До"
        />
        <input
          type="text"
          value={filters.responsible}
          onChange={e => setFilters({...filters, responsible: e.target.value})}
          className="border rounded px-3 py-2"
          placeholder="Ответственный"
        />
        <input
          type="text"
          value={filters.market}
          onChange={e => setFilters({...filters, market: e.target.value})}
          className="border rounded px-3 py-2"
          placeholder="Рынок"
        />
        <button
          onClick={handleApply}
          className="bg-blue-600 text-white rounded px-4 py-2 hover:bg-blue-700"
        >
          Применить
        </button>
      </div>
    </div>
  );
}
```

### Экспорт в Excel (Backend)

```typescript
// backend/src/modules/amo-events/amo-events.controller.ts
import * as Excel from 'exceljs';

@Get('export')
async exportToExcel(
  @Res() res: Response,
  @Query() filters: any
) {
  const events = await this.service.getEvents(filters);
  
  const workbook = new Excel.Workbook();
  const worksheet = workbook.addWorksheet('Events');
  
  // Заголовки
  worksheet.columns = [
    { header: 'Lead ID', key: 'leadId', width: 10 },
    { header: 'Date Created', key: 'dateCreated', width: 20 },
    { header: 'Event Type', key: 'eventType', width: 15 },
    // ... остальные колонки
  ];
  
  // Данные
  events.forEach(event => {
    worksheet.addRow(event);
  });
  
  // Отправка файла
  res.setHeader(
    'Content-Type',
    'application/vnd.openxmlformats-officedocument.spreadsheetml.sheet'
  );
  res.setHeader(
    'Content-Disposition',
    'attachment; filename=events.xlsx'
  );
  
  await workbook.xlsx.write(res);
  res.end();
}
```

---

## ✅ Чек-лист перед началом

Перед разработкой новых функций убедитесь:

- [ ] Backend работает без ошибок
- [ ] Frontend загружается правильно
- [ ] Даты корректные (проверено с AmoCRM)
- [ ] Все 92 поля отображаются
- [ ] Нет ошибок в консоли браузера
- [ ] База данных синхронизирована
- [ ] Все кастомные поля заполнены

**Если всё ОК - можно начинать разработку!** 🚀

---

**Вопросы?** Спрашивайте какую функцию внедрить первой!

