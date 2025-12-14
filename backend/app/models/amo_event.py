"""
AmoEvent model - Comprehensive event tracking with 92 fields from AmoCRM
Exact replica of the TypeScript Prisma schema
"""
from sqlalchemy import Column, Integer, String, Boolean, DateTime, Numeric, JSON, Index
from sqlalchemy.sql import func
from app.database import Base


class AmoEvent(Base):
    __tablename__ = "amo_events"

    id = Column(Integer, primary_key=True, index=True, autoincrement=True)

    # ========================================
    # CORE EVENT FIELDS (Обязательные поля события)
    # ========================================
    date_created = Column(DateTime(timezone=True), server_default=func.now(), nullable=False, index=True)
    event_id = Column(String, unique=True, nullable=False)
    event_created_at = Column(Integer, nullable=True, index=True)
    event_type = Column(String, nullable=True, index=True)
    event_created_by_name = Column(String, nullable=True)
    event_created_by_id = Column(Integer, nullable=True)

    # ========================================
    # LEAD BASIC INFO (Основная информация о лиде)
    # ========================================
    lead_id = Column(Integer, nullable=True, index=True)
    lead_url = Column(String, nullable=True)
    lead_name = Column(String, nullable=True)
    lead_created_at = Column(Integer, nullable=True)
    lead_updated_at = Column(Integer, nullable=True)
    lead_status_active = Column(Boolean, default=True, nullable=True)

    # ========================================
    # LEAD RESPONSIBLE & PIPELINE (Ответственный и воронка)
    # ========================================
    lead_responsible_user_name = Column(String, nullable=True)
    lead_responsible_user_id = Column(Integer, nullable=True, index=True)
    lead_responsible_user_group = Column(String, nullable=True)
    lead_pipeline_name = Column(String, nullable=True)
    lead_pipeline_id = Column(Integer, nullable=True, index=True)
    lead_status_name = Column(String, nullable=True)
    lead_status_id = Column(Integer, nullable=True, index=True)
    event_old_status_id = Column(Integer, nullable=True)

    # ========================================
    # LEAD CUSTOM FIELDS (Кастомные поля AmoCRM)
    # ========================================
    lead_request_location = Column(String, nullable=True)
    lead_customer_category = Column(String, nullable=True)
    lead_lead_source = Column(String, nullable=True)
    lead_source = Column(String, nullable=True)  # Источник (для фронтенда)
    lead_source_details = Column(String, nullable=True)
    lead_language = Column(String, nullable=True)
    lead_meeting = Column(String, nullable=True)
    lead_deal_type = Column(String, nullable=True)
    lead_decline_reason = Column(String, nullable=True)

    # ========================================
    # LEAD SPEED METRICS (Скорость реакции)
    # ========================================
    lead_first_call_speed = Column(Integer, nullable=True)
    lead_first_message_speed = Column(Integer, nullable=True)
    lead_chat_resp_speed = Column(Integer, nullable=True)

    # ========================================
    # LEAD DATES & IDS (Даты и идентификаторы)
    # ========================================
    lead_date_of_deposit = Column(Integer, nullable=True)
    lead_date_of_start = Column(Integer, nullable=True)
    lead_partner_id = Column(String, nullable=True)

    # ========================================
    # LEAD UTM & TRACKING (UTM метки и отслеживание)
    # ========================================
    lead_utm_source = Column(String, nullable=True)
    lead_utm_medium = Column(String, nullable=True)
    lead_utm_campaign = Column(String, nullable=True)
    lead_utm_term = Column(String, nullable=True)
    lead_utm_content = Column(String, nullable=True)
    lead_utm_referrer = Column(String, nullable=True)
    lead_ym_uid = Column(String, nullable=True)
    lead_cookies = Column(String, nullable=True)
    lead_referer = Column(String, nullable=True)
    lead_referrer = Column(String, nullable=True)
    lead_gclientid = Column(String, nullable=True)
    lead_gclid = Column(String, nullable=True)

    # ========================================
    # LEAD STATUS FLAGS (Флаги статусов)
    # ========================================
    lead_new_lead = Column(Boolean, default=False, nullable=True)
    lead_taken_into_work = Column(Boolean, default=False, nullable=True)
    lead_no_answer = Column(Boolean, default=False, nullable=True)
    lead_client_responded = Column(Boolean, default=False, nullable=True)
    lead_qualified = Column(Integer, default=0, nullable=True)
    lead_meeting_is_scheduled = Column(Integer, default=0, nullable=True)
    lead_meeting_took_place = Column(Integer, default=0, nullable=True)
    lead_meeting_w_developer_done = Column(Integer, default=0, nullable=True)
    lead_deposit = Column(Integer, default=0, nullable=True)
    lead_the_first_payment_has_been_made = Column(Integer, default=0, nullable=True)
    lead_client_goal_met = Column(Boolean, default=False, nullable=True)
    lead_after_sales_service = Column(Boolean, default=False, nullable=True)
    lead_closed_reason_assigned = Column(String, nullable=True)

    # ========================================
    # LEAD AGENTS & CC (Агенты и колл-центр)
    # ========================================
    lead_initial_agent = Column(String, nullable=True)
    lead_lead_exchange = Column(String, nullable=True)
    lead_lead_exchange_iteration = Column(String, nullable=True)
    lead_qualified_by_cc = Column(String, nullable=True)
    lead_cc_responsible_user = Column(String, nullable=True)
    lead_confirmed_zoom_by_cc = Column(String, nullable=True)

    # ========================================
    # LEAD QUALITY & TEST (Качество и тестирование)
    # ========================================
    lead_is_test = Column(Boolean, default=False, nullable=True)
    lead_is_duplicate = Column(Boolean, default=False, nullable=True)
    lead_quality_control = Column(String, nullable=True)

    # ========================================
    # CONTACTS (Контакты)
    # ========================================
    contacts_id = Column(Integer, nullable=True)
    contacts_phones = Column(String, nullable=True)

    # ========================================
    # LEAD PROPERTY INFO (Информация о недвижимости)
    # ========================================
    lead_market_request = Column(String, nullable=True)
    lead_property_type = Column(String, nullable=True)
    lead_purpose_of_purchase = Column(String, nullable=True)
    lead_number_of_bedrooms = Column(String, nullable=True)
    lead_preferred_areas = Column(String, nullable=True)
    lead_price = Column(Numeric(precision=12, scale=2), nullable=True)

    # ========================================
    # LEAD ADDITIONAL INFO (Дополнительная информация)
    # ========================================
    lead_check_user = Column(String, nullable=True)
    lead_лидоруб = Column(String, nullable=True)
    lead_агент = Column(String, nullable=True)
    lead_comment_for_a_partner = Column(String, nullable=True)

    # ========================================
    # LEAD FORM & TRACKING (Формы и трекинг)
    # ========================================
    lead_checkbox = Column(String, nullable=True)
    lead_tranid = Column(String, nullable=True)
    lead_meeting_time = Column(String, nullable=True)
    lead_formname = Column(String, nullable=True)
    lead_formid = Column(String, nullable=True)
    lead_куда_отправить_презентацию = Column(String, nullable=True)
    lead_куда_отправить_каталог = Column(String, nullable=True)
    lead_orderid = Column(String, nullable=True)
    lead_paymentid = Column(String, nullable=True)
    lead_products = Column(String, nullable=True)
    lead_объявление = Column(String, nullable=True)
    lead_url_объявления = Column(String, nullable=True)
    lead_kontur_meeting = Column(String, nullable=True)

    # ========================================
    # LEGACY FIELDS (Устаревшие поля для совместимости)
    # ========================================
    lead_source = Column(String, nullable=True)  # Для статистики
    commission = Column(Numeric(precision=12, scale=2), nullable=True)
    cpl = Column(Numeric(precision=12, scale=2), nullable=True)
    cpl_snapshot = Column(Numeric(precision=12, scale=2), nullable=True)
    call_success = Column(String, nullable=True)

    # ========================================
    # SYSTEM FIELDS (Системные поля)
    # ========================================
    raw = Column(JSON, nullable=True)  # Сырые данные из AmoCRM
    updated_at = Column(DateTime(timezone=True), server_default=func.now(), onupdate=func.now(), nullable=False)

    # Indexes for performance (matching Prisma schema)
    __table_args__ = (
        Index('idx_lead_id', 'lead_id'),
        Index('idx_event_created_at', 'event_created_at'),
        Index('idx_event_type', 'event_type'),
        Index('idx_lead_responsible_user_id', 'lead_responsible_user_id'),
        Index('idx_lead_pipeline_id', 'lead_pipeline_id'),
        Index('idx_lead_status_id', 'lead_status_id'),
        Index('idx_date_created', 'date_created'),
    )

    def __repr__(self):
        return f"<AmoEvent(id={self.id}, event_id='{self.event_id}', lead_id={self.lead_id}, type='{self.event_type}')>"

    def to_dict(self):
        """
        Convert model to dictionary for JSON serialization.
        Returns OrderedDict to preserve field order (important for frontend).
        """
        from collections import OrderedDict
        
        # Используем OrderedDict для сохранения порядка полей
        # Порядок определяется порядком колонок в модели
        result = OrderedDict()
        for column in self.__table__.columns:
            value = getattr(self, column.name)
            
            # Handle special types
            if isinstance(value, Numeric):
                value = float(value) if value else None
            elif hasattr(value, 'isoformat'):  # DateTime
                # Ensure ISO string has timezone (UTC)
                iso_str = value.isoformat()
                if not iso_str.endswith('Z') and '+' not in iso_str and iso_str.count('-') < 3:
                    # Add 'Z' for UTC if no timezone specified
                    iso_str = iso_str + 'Z'
                value = iso_str
                
            result[column.name] = value
        return result

