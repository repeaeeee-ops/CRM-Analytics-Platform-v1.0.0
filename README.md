# CRM Analytics Platform

Полнофункциональная платформа аналитики CRM с интеграцией AmoCRM.

## 🚀 Быстрый старт

### Требования

- Python 3.11+
- Node.js 18+
- AmoCRM аккаунт с API доступом

### Установка

#### 1. Backend (Python)

```bash
cd backend
python -m venv venv
venv\Scripts\activate  # Windows
# или
source venv/bin/activate  # Linux/Mac

pip install -r requirements.txt
```

#### 2. Frontend (Next.js)

```bash
cd frontend
npm install
```

### Конфигурация

1. Скопируйте `.env.example` в `.env` в папке `backend/`
2. Заполните настройки AmoCRM:
   - `AMOCRM_CLIENT_ID`
   - `AMOCRM_CLIENT_SECRET`
   - `AMOCRM_BASE_DOMAIN`
   - `AMOCRM_REDIRECT_URI`

3. Получите токены авторизации (см. `backend/README.md`)

### Запуск

#### Автоматический запуск (рекомендуется)

```powershell
.\START_ALL.ps1
```

#### Ручной запуск

**Backend:**
```bash
cd backend
python app/main.py
```

**Frontend:**
```bash
cd frontend
npm run dev
```

Серверы будут доступны:
- Backend: http://localhost:3000
- Frontend: http://localhost:3001
- API Docs: http://localhost:3000/api/docs

## 📊 Возможности

- ✅ Полная синхронизация данных из AmoCRM (92 поля)
- ✅ Аналитика и отчеты
- ✅ Воронка продаж
- ✅ Анализ по источникам, агентам, филиалам
- ✅ Zoom встречи и аналитика
- ✅ Real-time дашборд
- ✅ REST API с полной документацией

## 🏗️ Архитектура

```
crm-analytics-platform/
├── backend/          # Python FastAPI backend
│   ├── app/
│   │   ├── main.py          # Главный файл приложения
│   │   ├── models/          # Модели данных (SQLAlchemy)
│   │   ├── routers/         # API эндпоинты
│   │   └── services/        # Бизнес-логика
│   └── requirements.txt
├── frontend/        # Next.js frontend
│   ├── src/
│   │   ├── app/             # Next.js pages
│   │   ├── components/      # React компоненты
│   │   └── lib/             # Утилиты и API клиент
│   └── package.json
└── README.md
```

## 📚 Документация

- [Backend README](backend/README.md)
- [API Documentation](http://localhost:3000/api/docs) (после запуска)
- [Инструкция по синхронизации](backend/ИНСТРУКЦИЯ_ПОЛНАЯ_СИНХРОНИЗАЦИЯ.md)

## 🔧 Технологии

**Backend:**
- FastAPI
- SQLAlchemy (SQLite)
- AmoCRM API v4
- OAuth 2.0

**Frontend:**
- Next.js 14
- React
- TypeScript
- Tailwind CSS

## 📝 Лицензия

Приватный проект

## 👥 Контакты

Для вопросов и поддержки обращайтесь к разработчикам проекта.

---

**Версия:** 1.0.0  
**Последнее обновление:** 2025-12-23
