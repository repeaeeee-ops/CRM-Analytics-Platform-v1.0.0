# 🚀 План миграции AmoCRM → База данных

## 📋 Задача
Создать полный кэш данных из AmoCRM в нашей БД со всеми полями из Excel-выгрузки.

---

## ✅ Что сделано

### 1. Обновлена схема базы данных (Prisma)
- ✅ Добавлены ВСЕ 80+ полей из требований
- ✅ Поля сгруппированы логически (event, lead, contacts, utm, etc.)
- ✅ Добавлены индексы для быстрых запросов
- ✅ Поддержка сырых данных (JSON) для расширяемости

---

## 🎯 План действий

### Этап 1: Миграция базы данных (сейчас)
```bash
cd backend
npx prisma migrate dev --name add_all_excel_fields
npx prisma generate
```

### Этап 2: Обновить сервис синхронизации
- Расширить `AmoEventsService.transformAmoDataToEvent()`
- Добавить маппинг для всех новых полей
- Обновить ID кастомных полей

### Этап 3: Полная синхронизация
- Запустить синхронизацию за последние 6 месяцев
- Проверить что все поля заполняются

### Этап 4: Инкрементальная синхронизация
- Настроить webhooks AmoCRM (опционально)
- Или периодический опрос каждые N минут

---

## 📊 Новые поля (80+)

### ✅ Обязательные поля события (9):
- date_created
- event_id
- event_created_at
- event_type
- event_created_by_name
- lead_id
- lead_url
- lead_created_at
- lead_updated_at

### ✅ Поля ответственного и воронки (8):
- lead_responsible_user_name
- lead_responsible_user_group
- lead_pipeline_name
- lead_status_name
- lead_status_active
- lead_name
- event_old_status_id
- lead_source (из статистики)

### ✅ Кастомные поля AmoCRM (20+):
- lead_request_location
- lead_customer_category
- lead_lead_source
- lead_source_details
- lead_language
- lead_meeting
- lead_deal_type
- lead_decline_reason
- lead_market_request
- lead_property_type
- lead_purpose_of_purchase
- lead_lead_exchange
- lead_check_user
- lead_date_of_start
- lead_лидоруб
- lead_number_of_bedrooms
- lead_preferred_areas
- lead_comment_for_a_partner
- lead_агент
- lead_quality_control
- И другие...

### ✅ Метрики скорости (3):
- lead_first_call_speed
- lead_first_message_speed
- lead_chat_resp_speed

### ✅ UTM метки (11):
- lead_utm_source
- lead_utm_medium
- lead_utm_campaign
- lead_utm_term
- lead_utm_content
- lead_utm_referrer
- lead_ym_uid
- lead_cookies
- lead_referer
- lead_gclientid
- lead_gclid

### ✅ Флаги статусов (15):
- lead_new_lead
- lead_taken_into_work
- lead_no_answer
- lead_client_responded
- lead_qualified
- lead_meeting_is_scheduled
- lead_meeting_took_place
- lead_meeting_w_developer_done
- lead_deposit
- lead_the_first_payment_has_been_made
- lead_client_goal_met
- lead_after_sales_service
- lead_closed_reason_assigned
- lead_is_test
- lead_is_duplicate

### ✅ Агенты и колл-центр (6):
- lead_initial_agent
- lead_lead_exchange_iteration
- lead_qualified_by_cc
- lead_cc_responsible_user
- lead_confirmed_zoom_by_cc
- lead_quality_control

### ✅ Контакты (2):
- contacts_id
- contacts_phones

### ✅ Формы и трекинг (15+):
- lead_checkbox
- lead_tranid
- lead_meeting_time
- lead_formname
- lead_formid
- lead_куда_отправить_презентацию
- lead_orderid
- lead_paymentid
- lead_products
- lead_price
- lead_куда_отправить_каталог
- lead_referrer
- lead_объявление
- lead_url_объявления
- lead_kontur_meeting

---

## 🔧 Технические детали

### Индексы для быстрых запросов:
```
@@index([leadId])
@@index([eventCreatedAt])
@@index([eventType])
@@index([leadResponsibleUserId])
@@index([leadPipelineId])
@@index([leadStatusId])
@@index([dateCreated])
```

### Типы данных:
- `String` - текстовые поля
- `Int` - целые числа, ID, timestamps
- `Boolean` - флаги да/нет
- `Decimal` - финансовые данные (цена, комиссия)
- `DateTime` - даты с временем
- `Json` - сырые данные для расширяемости

---

## 📝 Следующие шаги

1. **Запустить миграцию БД**
2. **Обновить сервис синхронизации**
3. **Добавить эндпоинты для фильтрации**
4. **Протестировать на реальных данных**
5. **Сверить с Excel-выгрузкой**

---

## 🎯 Критерии готовности

- [ ] Все 80+ полей в базе данных
- [ ] Миграция выполнена без ошибок
- [ ] Сервис синхронизации обновлен
- [ ] Данные корректно заполняются
- [ ] Есть API для фильтрации
- [ ] Проверка на реальных данных

