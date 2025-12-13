"""
Скрипт для сравнения структуры нашей таблицы AmoEvent с Google Sheets
"""
import sys
import io
from app.database import SessionLocal
from app.models.amo_event import AmoEvent
from sqlalchemy.inspection import inspect

# Исправление кодировки для Windows
sys.stdout = io.TextIOWrapper(sys.stdout.buffer, encoding='utf-8')
sys.stderr = io.TextIOWrapper(sys.stderr.buffer, encoding='utf-8')

def get_all_columns():
    """Получить все колонки из модели AmoEvent"""
    columns = inspect(AmoEvent).columns
    return [(col.name, str(col.type)) for col in columns]

def get_sample_data(limit=5):
    """Получить примеры данных из БД"""
    db = SessionLocal()
    try:
        events = db.query(AmoEvent).limit(limit).all()
        return [event.to_dict() for event in events]
    finally:
        db.close()

def main():
    print("=" * 80)
    print("СРАВНЕНИЕ СТРУКТУРЫ ТАБЛИЦЫ AmoEvent С GOOGLE SHEETS")
    print("=" * 80)
    print()
    
    # Получаем все колонки
    columns = get_all_columns()
    
    print(f"📊 ВСЕГО КОЛОНОК В НАШЕЙ ТАБЛИЦЕ: {len(columns)}")
    print()
    print("=" * 80)
    print("СПИСОК ВСЕХ ПОЛЕЙ (в порядке как в БД):")
    print("=" * 80)
    print()
    
    # Группируем по категориям
    categories = {
        "CORE EVENT FIELDS": [
            "id", "date_created", "event_id", "event_created_at", "event_type",
            "event_created_by_name", "event_created_by_id"
        ],
        "LEAD BASIC INFO": [
            "lead_id", "lead_url", "lead_name", "lead_created_at", "lead_updated_at",
            "lead_status_active"
        ],
        "LEAD RESPONSIBLE & PIPELINE": [
            "lead_responsible_user_name", "lead_responsible_user_id", "lead_responsible_user_group",
            "lead_pipeline_name", "lead_pipeline_id", "lead_status_name", "lead_status_id",
            "event_old_status_id"
        ],
        "LEAD CUSTOM FIELDS": [
            "lead_request_location", "lead_customer_category", "lead_lead_source", "lead_source",
            "lead_source_details", "lead_language", "lead_meeting", "lead_deal_type", "lead_decline_reason"
        ],
        "LEAD SPEED METRICS": [
            "lead_first_call_speed", "lead_first_message_speed", "lead_chat_resp_speed"
        ],
        "LEAD DATES & IDS": [
            "lead_date_of_deposit", "lead_date_of_start", "lead_partner_id"
        ],
        "LEAD UTM & TRACKING": [
            "lead_utm_source", "lead_utm_medium", "lead_utm_campaign", "lead_utm_term",
            "lead_utm_content", "lead_utm_referrer", "lead_ym_uid", "lead_cookies",
            "lead_referer", "lead_referrer", "lead_gclientid", "lead_gclid"
        ],
        "LEAD STATUS FLAGS": [
            "lead_new_lead", "lead_taken_into_work", "lead_no_answer", "lead_client_responded",
            "lead_qualified", "lead_meeting_is_scheduled", "lead_meeting_took_place",
            "lead_meeting_w_developer_done", "lead_deposit", "lead_the_first_payment_has_been_made",
            "lead_client_goal_met", "lead_after_sales_service", "lead_closed_reason_assigned"
        ],
        "LEAD AGENTS & CC": [
            "lead_initial_agent", "lead_lead_exchange", "lead_lead_exchange_iteration",
            "lead_qualified_by_cc", "lead_cc_responsible_user", "lead_confirmed_zoom_by_cc"
        ],
        "LEAD QUALITY & TEST": [
            "lead_is_test", "lead_is_duplicate", "lead_quality_control"
        ],
        "CONTACTS": [
            "contacts_id", "contacts_phones"
        ],
        "LEAD PROPERTY INFO": [
            "lead_market_request", "lead_property_type", "lead_purpose_of_purchase",
            "lead_number_of_bedrooms", "lead_preferred_areas", "lead_price"
        ],
        "LEAD ADDITIONAL INFO": [
            "lead_check_user", "lead_лидоруб", "lead_агент", "lead_comment_for_a_partner"
        ],
        "LEAD FORM & TRACKING": [
            "lead_checkbox", "lead_tranid", "lead_meeting_time", "lead_formname", "lead_formid",
            "lead_куда_отправить_презентацию", "lead_куда_отправить_каталог", "lead_orderid",
            "lead_paymentid", "lead_products", "lead_объявление", "lead_url_объявления", "lead_kontur_meeting"
        ],
        "LEGACY FIELDS": [
            "commission", "cpl", "cpl_snapshot", "call_success"
        ],
        "SYSTEM FIELDS": [
            "raw", "updated_at"
        ]
    }
    
    # Выводим по категориям
    for category, field_names in categories.items():
        print(f"\n📁 {category}:")
        print("-" * 80)
        for i, (col_name, col_type) in enumerate(columns, 1):
            if col_name in field_names:
                print(f"  {i:3d}. {col_name:50s} ({col_type})")
    
    # Выводим все поля в одном списке для копирования
    print()
    print("=" * 80)
    print("ВСЕ ПОЛЯ В ОДНОМ СПИСКЕ (для копирования в Google Sheets):")
    print("=" * 80)
    print()
    for i, (col_name, col_type) in enumerate(columns, 1):
        print(f"{i:3d}. {col_name}")
    
    # Получаем примеры данных
    print()
    print("=" * 80)
    print("ПРИМЕРЫ ДАННЫХ (первые 3 записи):")
    print("=" * 80)
    print()
    
    sample_data = get_sample_data(3)
    if sample_data:
        # Показываем только ключевые поля
        key_fields = [
            "id", "event_id", "lead_id", "lead_name", "lead_responsible_user_name",
            "lead_responsible_user_group", "contacts_id", "contacts_phones", "lead_source"
        ]
        
        for idx, event in enumerate(sample_data, 1):
            print(f"\n📋 Запись #{idx}:")
            for field in key_fields:
                value = event.get(field)
                if value is not None:
                    # Обрезаем длинные значения
                    if isinstance(value, str) and len(value) > 50:
                        value = value[:50] + "..."
                    print(f"  {field:35s} = {value}")
    
    print()
    print("=" * 80)
    print("ИНСТРУКЦИЯ ДЛЯ СРАВНЕНИЯ:")
    print("=" * 80)
    print()
    print("1. Откройте Google Sheets таблицу:")
    print("   https://docs.google.com/spreadsheets/d/10EU73GZJdrrf3fwsDFtcMma9fFNSproIa_inGNqfoWU/edit")
    print()
    print("2. Сравните заголовки столбцов в Google Sheets с нашим списком полей выше")
    print()
    print("3. Проверьте:")
    print("   - Все ли наши поля есть в Google Sheets?")
    print("   - Есть ли в Google Sheets поля, которых нет у нас?")
    print("   - Совпадает ли порядок полей?")
    print("   - Совпадают ли типы данных?")
    print()
    print("4. Обратите внимание на:")
    print("   - Названия полей (snake_case vs camelCase)")
    print("   - Порядок полей")
    print("   - Дополнительные поля в Google Sheets")
    print()
    print("=" * 80)

if __name__ == "__main__":
    main()

