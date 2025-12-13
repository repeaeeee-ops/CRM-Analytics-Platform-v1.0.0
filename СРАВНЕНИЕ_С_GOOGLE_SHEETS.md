# 📊 СРАВНЕНИЕ С GOOGLE SHEETS

## 🔗 Ссылка на Google Sheets:
https://docs.google.com/spreadsheets/d/10EU73GZJdrrf3fwsDFtcMma9fFNSproIa_inGNqfoWU/edit?gid=1794859943#gid=1794859943

## 📋 Наша таблица AmoEvent

### Всего полей: **101**

### Структура по категориям:

#### 1. CORE EVENT FIELDS (7 полей)
- id
- date_created
- event_id
- event_created_at
- event_type
- event_created_by_name
- event_created_by_id

#### 2. LEAD BASIC INFO (6 полей)
- lead_id
- lead_url
- lead_name
- lead_created_at
- lead_updated_at
- lead_status_active

#### 3. LEAD RESPONSIBLE & PIPELINE (8 полей)
- lead_responsible_user_name
- lead_responsible_user_id
- lead_responsible_user_group
- lead_pipeline_name
- lead_pipeline_id
- lead_status_name
- lead_status_id
- event_old_status_id

#### 4. LEAD CUSTOM FIELDS (9 полей)
- lead_request_location
- lead_customer_category
- lead_lead_source
- lead_source
- lead_source_details
- lead_language
- lead_meeting
- lead_deal_type
- lead_decline_reason

#### 5. LEAD SPEED METRICS (3 поля)
- lead_first_call_speed
- lead_first_message_speed
- lead_chat_resp_speed

#### 6. LEAD DATES & IDS (3 поля)
- lead_date_of_deposit
- lead_date_of_start
- lead_partner_id

#### 7. LEAD UTM & TRACKING (12 полей)
- lead_utm_source
- lead_utm_medium
- lead_utm_campaign
- lead_utm_term
- lead_utm_content
- lead_utm_referrer
- lead_ym_uid
- lead_cookies
- lead_referer
- lead_referrer
- lead_gclientid
- lead_gclid

#### 8. LEAD STATUS FLAGS (13 полей)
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

#### 9. LEAD AGENTS & CC (6 полей)
- lead_initial_agent
- lead_lead_exchange
- lead_lead_exchange_iteration
- lead_qualified_by_cc
- lead_cc_responsible_user
- lead_confirmed_zoom_by_cc

#### 10. LEAD QUALITY & TEST (3 поля)
- lead_is_test
- lead_is_duplicate
- lead_quality_control

#### 11. CONTACTS (2 поля)
- contacts_id
- contacts_phones

#### 12. LEAD PROPERTY INFO (6 полей)
- lead_market_request
- lead_property_type
- lead_purpose_of_purchase
- lead_number_of_bedrooms
- lead_preferred_areas
- lead_price

#### 13. LEAD ADDITIONAL INFO (4 поля)
- lead_check_user
- lead_лидоруб
- lead_агент
- lead_comment_for_a_partner

#### 14. LEAD FORM & TRACKING (13 полей)
- lead_checkbox
- lead_tranid
- lead_meeting_time
- lead_formname
- lead_formid
- lead_куда_отправить_презентацию
- lead_куда_отправить_каталог
- lead_orderid
- lead_paymentid
- lead_products
- lead_объявление
- lead_url_объявления
- lead_kontur_meeting

#### 15. LEGACY FIELDS (4 поля)
- commission
- cpl
- cpl_snapshot
- call_success

#### 16. SYSTEM FIELDS (2 поля)
- raw
- updated_at

## 🔍 Как сравнить:

1. Запустите скрипт:
   ```bash
   cd backend
   python compare_with_google_sheets.py
   ```

2. Откройте Google Sheets и сравните:
   - Количество столбцов
   - Названия столбцов
   - Порядок столбцов
   - Типы данных

3. Проверьте различия:
   - Какие поля есть в Google Sheets, но нет у нас?
   - Какие поля есть у нас, но нет в Google Sheets?
   - Совпадает ли порядок?

## 📝 Примечания:

- Наша таблица использует **snake_case** для названий полей
- Google Sheets может использовать другой формат (camelCase или другой)
- Порядок полей может отличаться
- Некоторые поля могут быть объединены или разделены

