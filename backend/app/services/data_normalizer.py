"""
Data Normalizer Service
Гарантирует правильный порядок и маппинг полей для frontend таблицы
"""
from typing import Dict, List, Any
from collections import OrderedDict
from loguru import logger


class DataNormalizer:
    """
    Нормализует данные событий для frontend таблицы
    Гарантирует правильный маппинг заголовков к полям данных
    """
    
    # Правильный порядок полей для таблицы (соответствует заголовкам)
    COLUMN_FIELD_MAPPING = {
        # Основные поля события
        'date_created': 'date_created',
        'event_id': 'event_id',
        'event_created_at': 'event_created_at',
        'event_type': 'event_type',
        'event_created_by_name': 'event_created_by_name',
        'lead_id': 'lead_id',
        'lead_url': 'lead_url',
        'lead_created_at': 'lead_created_at',
        'lead_updated_at': 'lead_updated_at',
        'lead_responsible_user_name': 'lead_responsible_user_name',
        'lead_pipeline_name': 'lead_pipeline_name',
        'lead_status_name': 'lead_status_name',
        'lead_request_location': 'lead_request_location',
        'lead_customer_category': 'lead_customer_category',
        'lead_lead_source': 'lead_lead_source',
        'lead_source_details': 'lead_source_details',
        'lead_language': 'lead_language',
        'lead_meeting': 'lead_meeting',
        'lead_deal_type': 'lead_deal_type',
        'lead_decline_reason': 'lead_decline_reason',
        'lead_first_call_speed': 'lead_first_call_speed',
        'lead_first_message_speed': 'lead_first_message_speed',
        'lead_date_of_deposit': 'lead_date_of_deposit',
        'lead_partner_id': 'lead_partner_id',
        'lead_utm_source': 'lead_utm_source',
        'lead_utm_medium': 'lead_utm_medium',
        'lead_utm_campaign': 'lead_utm_campaign',
        'lead_utm_term': 'lead_utm_term',
        'lead_utm_content': 'lead_utm_content',
        'lead_utm_referrer': 'lead_utm_referrer',
        'lead_new_lead': 'lead_new_lead',
        'lead_taken_into_work': 'lead_taken_into_work',
        'lead_no_answer': 'lead_no_answer',
        'lead_client_responded': 'lead_client_responded',
        'lead_qualified': 'lead_qualified',
        'lead_meeting_is_scheduled': 'lead_meeting_is_scheduled',
        'lead_meeting_took_place': 'lead_meeting_took_place',
        'lead_meeting_w_developer_done': 'lead_meeting_w_developer_done',
        'lead_deposit': 'lead_deposit',
        'lead_the_first_payment_has_been_made': 'lead_the_first_payment_has_been_made',
        'lead_client_goal_met': 'lead_client_goal_met',
        'lead_after_sales_service': 'lead_after_sales_service',
        'lead_closed_reason_assigned': 'lead_closed_reason_assigned',
        'lead_initial_agent': 'lead_initial_agent',
        'lead_lead_exchange_iteration': 'lead_lead_exchange_iteration',
        'lead_qualified_by_cc': 'lead_qualified_by_cc',
        'lead_cc_responsible_user': 'lead_cc_responsible_user',
        'lead_confirmed_zoom_by_cc': 'lead_confirmed_zoom_by_cc',
        'lead_is_test': 'lead_is_test',
        'lead_is_duplicate': 'lead_is_duplicate',
        'event_old_status_id': 'event_old_status_id',
        # КРИТИЧЕСКИ ВАЖНЫЕ ПОЛЯ - правильный маппинг
        'lead_source': 'lead_source',  # "Источник из статистики" → lead_source
        'lead_responsible_user_group': 'lead_responsible_user_group',  # "AMO Group" → lead_responsible_user_group
        'contacts_id': 'contacts_id',  # "Контакты ID" → contacts_id
        'contacts_phones': 'contacts_phones',  # "Телефоны" → contacts_phones
        'lead_status_active': 'lead_status_active',
        'lead_name': 'lead_name',
        # Остальные поля...
        'lead_market_request': 'lead_market_request',
        'lead_property_type': 'lead_property_type',
        'lead_lead_exchange': 'lead_lead_exchange',
        'lead_purpose_of_purchase': 'lead_purpose_of_purchase',
        'lead_check_user': 'lead_check_user',
        'lead_date_of_start': 'lead_date_of_start',
        'lead_лидоруб': 'lead_лидоруб',
        'lead_number_of_bedrooms': 'lead_number_of_bedrooms',
        'lead_preferred_areas': 'lead_preferred_areas',
        'lead_comment_for_a_partner': 'lead_comment_for_a_partner',
        'lead_агент': 'lead_агент',
        'lead_quality_control': 'lead_quality_control',
        'lead_checkbox': 'lead_checkbox',
        'lead_tranid': 'lead_tranid',
        'lead_ym_uid': 'lead_ym_uid',
        'lead_cookies': 'lead_cookies',
        'lead_referer': 'lead_referer',
        'lead_meeting_time': 'lead_meeting_time',
        'lead_formname': 'lead_formname',
        'lead_formid': 'lead_formid',
        'lead_куда_отправить_презентацию': 'lead_куда_отправить_презентацию',
        'lead_orderid': 'lead_orderid',
        'lead_paymentid': 'lead_paymentid',
        'lead_products': 'lead_products',
        'lead_объявление': 'lead_объявление',
        'lead_url_объявления': 'lead_url_объявления',
        'lead_kontur_meeting': 'lead_kontur_meeting',
        'commission': 'commission',
        'cpl': 'cpl',
        'cpl_snapshot': 'cpl_snapshot',
        'call_success': 'call_success',
    }
    
    @staticmethod
    def normalize_event_row(row: Dict[str, Any]) -> OrderedDict:
        """
        Нормализует одну строку события для frontend таблицы
        
        КРИТИЧЕСКИ ВАЖНО: Frontend читает данные не по ключам, а по порядку/индексам!
        Поэтому нужно упорядочить JSON так, чтобы ключи шли в правильном порядке,
        который соответствует визуальному порядку колонок на frontend.
        
        Порядок колонок на frontend (согласно page.tsx):
        1. event_old_status_id
        2. lead_source ("Источник из статистики")
        3. lead_responsible_user_group ("AMO Group")
        4. contacts_id ("Контакты ID")
        5. contacts_phones ("Телефоны")
        6. (пустая колонка)
        7. lead_status_active
        8. lead_name
        9. lead_market_request
        10. lead_property_type
        ... и остальные поля
        
        Args:
            row: Словарь с данными события (из transform_amo_data_to_event или to_dict)
        
        Returns:
            OrderedDict с упорядоченными ключами в правильной последовательности
        """
        # Определяем правильный порядок ключей, соответствующий ТОЧНО порядку колонок на frontend
        # Это критически важно, так как frontend может использовать индексную привязку
        # Порядок основан на ТОЧНОМ порядке заголовков и ячеек в page.tsx
        # Сверено с заголовками (строки 314-408) и ячейками (строки 537-661)
        ordered_keys = [
            # Основные поля события (в начале таблицы) - позиции 1-5
            'date_created',           # Позиция 1 (строка 314, 538)
            'event_id',               # Позиция 2 (строка 315, 546)
            'event_created_at',       # Позиция 3 (строка 316, 547)
            'event_type',             # Позиция 4 (строка 317, 548)
            'event_created_by_name',  # Позиция 5 (строка 318, 549)
            # Основная информация о лиде - позиции 6-11
            'lead_id',                # Позиция 6 (строка 319, 550)
            'lead_created_at',        # Позиция 7 (строка 320, 564)
            'lead_updated_at',         # Позиция 8 (строка 321, 565)
            'lead_responsible_user_name',  # Позиция 9 (строка 322, 566)
            'lead_pipeline_name',     # Позиция 10 (строка 323, 567)
            'lead_status_name',       # Позиция 11 (строка 324, 568)
            # Категории лида - позиции 12-19
            'lead_request_location',  # Позиция 12 (строка 325, 569)
            'lead_customer_category', # Позиция 13 (строка 326, 570)
            'lead_lead_source',       # Позиция 14 (строка 327, 571)
            'lead_source_details',    # Позиция 15 (строка 328, 572)
            'lead_language',          # Позиция 16 (строка 329, 573)
            'lead_meeting',           # Позиция 17 (строка 330, 574)
            'lead_deal_type',         # Позиция 18 (строка 331, 575)
            'lead_decline_reason',    # Позиция 19 (строка 332, 576)
            # Скорость реакции - позиции 20-22
            'lead_first_call_speed',   # Позиция 20 (строка 333, 577)
            'lead_first_message_speed', # Позиция 21 (строка 334, 578)
            'lead_date_of_deposit',   # Позиция 22 (строка 335, 579)
            # Партнер и UTM - позиции 23-29
            'lead_partner_id',        # Позиция 23 (строка 336, 580)
            'lead_utm_source',        # Позиция 24 (строка 337, 581)
            'lead_utm_medium',        # Позиция 25 (строка 338, 582)
            'lead_utm_campaign',      # Позиция 26 (строка 339, 583)
            'lead_utm_term',          # Позиция 27 (строка 340, 584)
            'lead_utm_content',       # Позиция 28 (строка 341, 585)
            'lead_utm_referrer',      # Позиция 29 (строка 342, 586)
            # Флаги статусов - позиции 30-41
            'lead_new_lead',          # Позиция 30 (строка 343, 587)
            'lead_taken_into_work',   # Позиция 31 (строка 344, 588)
            'lead_no_answer',         # Позиция 32 (строка 345, 589)
            'lead_client_responded',  # Позиция 33 (строка 346, 590)
            'lead_qualified',         # Позиция 34 (строка 347, 591)
            'lead_meeting_is_scheduled', # Позиция 35 (строка 348, 592)
            'lead_meeting_took_place',  # Позиция 36 (строка 349, 593)
            'lead_meeting_w_developer_done', # Позиция 37 (строка 350, 594)
            'lead_deposit',           # Позиция 38 (строка 351, 595)
            'lead_the_first_payment_has_been_made', # Позиция 39 (строка 352, 596)
            'lead_client_goal_met',   # Позиция 40 (строка 353, 597)
            'lead_after_sales_service', # Позиция 41 (строка 354, 598)
            # Закрытие сделки - позиция 42 (colSpan=2, но одна колонка данных)
            'lead_closed_reason_assigned', # Позиция 42 (строка 355, 599)
            # Агенты и CC - позиции 43-47
            'lead_initial_agent',     # Позиция 43 (строка 356, 601) - после пустой колонки lead_closed_reason_assigned
            'lead_lead_exchange_iteration', # Позиция 44 (строка 357, 602)
            'lead_qualified_by_cc',   # Позиция 45 (строка 358, 603)
            'lead_cc_responsible_user', # Позиция 46 (строка 359, 604) - colSpan=2, но одна колонка данных
            'lead_confirmed_zoom_by_cc', # Позиция 47 (строка 360, 606) - colSpan=2, но одна колонка данных
            # Тест и дубликаты - позиции 48-49
            'lead_is_test',           # Позиция 48 (строка 361, 608)
            'lead_is_duplicate',      # Позиция 49 (строка 400, 609) - но в заголовках это позже!
            # Пустые колонки (позиции 50-54) - пропускаем, данных нет
            # КРИТИЧЕСКИ ВАЖНЫЕ ПОЛЯ - позиции 55-60 (после пустых колонок)
            'event_old_status_id',    # Позиция 55 (строка 367, 613) - ПЕРЕД lead_source
            'lead_source',            # Позиция 56 (строка 368, 615) - "Источник из статистики"
            'lead_responsible_user_group', # Позиция 57 (строка 369, 617) - "AMO Group"
            'contacts_id',            # Позиция 58 (строка 370, 619) - "Контакты ID"
            'contacts_phones',        # Позиция 59 (строка 371, 621) - "Телефоны"
            'lead_status_active',     # Позиция 60 (строка 372, 625) - после пустой колонки
            # Основная информация о лиде (продолжение) - позиции 61-67
            'lead_name',             # Позиция 61 (строка 373, 627)
            'lead_market_request',    # Позиция 62 (строка 374, 628)
            'lead_property_type',     # Позиция 63 (строка 375, 629)
            'lead_lead_exchange',     # Позиция 64 (строка 376, 630)
            'lead_purpose_of_purchase', # Позиция 65 (строка 377, 631)
            'lead_check_user',        # Позиция 66 (строка 378, 632)
            'lead_date_of_start',     # Позиция 67 (строка 379, 633)
            # Дополнительные поля - позиции 68-87
            'lead_лидоруб',          # Позиция 68 (строка 380, 634)
            'lead_number_of_bedrooms', # Позиция 69 (строка 381, 635)
            'lead_preferred_areas',   # Позиция 70 (строка 382, 636)
            'lead_comment_for_a_partner', # Позиция 71 (строка 383, 637)
            'lead_агент',            # Позиция 72 (строка 384, 638)
            'lead_quality_control',  # Позиция 73 (строка 385, 639)
            'lead_checkbox',         # Позиция 74 (строка 386, 640)
            'lead_tranid',           # Позиция 75 (строка 387, 641)
            'lead_ym_uid',           # Позиция 76 (строка 388, 642)
            'lead_cookies',           # Позиция 77 (строка 389, 643)
            'lead_referer',           # Позиция 78 (строка 390, 644)
            'lead_meeting_time',      # Позиция 79 (строка 391, 645)
            'lead_formname',         # Позиция 80 (строка 392, 646)
            'lead_formid',           # Позиция 81 (строка 393, 647)
            'lead_куда_отправить_презентацию', # Позиция 82 (строка 394, 648)
            'lead_orderid',          # Позиция 83 (строка 395, 649)
            'lead_paymentid',        # Позиция 84 (строка 396, 650)
            'lead_products',         # Позиция 85 (строка 397, 651)
            'lead_price',            # Позиция 86 (строка 398, 652)
            'lead_куда_отправить_каталог', # Позиция 87 (строка 399, 653)
            # Финальные поля - позиции 88-94
            'lead_is_duplicate',     # Позиция 88 (строка 400, 654) - после lead_куда_отправить_каталог
            'lead_referrer',         # Позиция 89 (строка 401, 655)
            'lead_chat_resp_speed',  # Позиция 90 (строка 402, 656)
            'lead_gclientid',       # Позиция 91 (строка 403, 657)
            'lead_gclid',           # Позиция 92 (строка 404, 658)
            'lead_объявление',      # Позиция 93 (строка 405, 659)
            'lead_url_объявления',   # Позиция 94 (строка 406, 660)
            'lead_kontur_meeting',   # Позиция 95 (строка 407, 661)
            # Дополнительные системные поля (если есть)
            'lead_url',              # Используется для ссылок, но не отображается отдельной колонкой
            'commission',
            'cpl',
            'cpl_snapshot',
            'call_success',
        ]
        
        # Собираем все остальные ключи из row, которых нет в ordered_keys
        other_keys = [key for key in row.keys() if key not in ordered_keys]
        other_keys.sort()  # Сортируем для предсказуемости
        
        # Создаем OrderedDict с правильным порядком ключей
        normalized = OrderedDict()
        
        # Сначала добавляем ключи в правильном порядке (только те, что есть в row)
        for key in ordered_keys:
            if key in row:
                normalized[key] = row.get(key)
        
        # Затем добавляем остальные ключи из row, которых нет в ordered_keys
        for key in other_keys:
            if key in row:
                normalized[key] = row.get(key)
        
        # Логируем для отладки (только первые несколько строк)
        if hasattr(DataNormalizer, '_debug_counter'):
            DataNormalizer._debug_counter += 1
        else:
            DataNormalizer._debug_counter = 1
        
        if DataNormalizer._debug_counter <= 3:
            # Получаем список ключей для проверки порядка
            keys_list = list(normalized.keys())
            # Находим позиции критически важных полей
            try:
                lead_source_idx = keys_list.index('lead_source')
                group_idx = keys_list.index('lead_responsible_user_group')
                contacts_id_idx = keys_list.index('contacts_id')
                contacts_phones_idx = keys_list.index('contacts_phones')
                event_old_status_idx = keys_list.index('event_old_status_id')
                lead_status_active_idx = keys_list.index('lead_status_active')
                lead_name_idx = keys_list.index('lead_name')
            except ValueError:
                lead_source_idx = group_idx = contacts_id_idx = contacts_phones_idx = -1
                event_old_status_idx = lead_status_active_idx = lead_name_idx = -1
            
            logger.info(f"🔍 DEBUG [{DataNormalizer._debug_counter}]: JSON key order verification", {
                "total_keys": len(keys_list),
                "event_old_status_id_position": event_old_status_idx,
                "lead_source_position": lead_source_idx,
                "lead_responsible_user_group_position": group_idx,
                "contacts_id_position": contacts_id_idx,
                "contacts_phones_position": contacts_phones_idx,
                "lead_status_active_position": lead_status_active_idx,
                "lead_name_position": lead_name_idx,
                "first_10_keys": keys_list[:10],
                "keys_around_critical": keys_list[max(0, lead_source_idx-3):lead_source_idx+8] if lead_source_idx >= 0 else [],
                "last_10_keys": keys_list[-10:],
            })
        
        return normalized
    
    @staticmethod
    def normalize_events_list(events: List[Dict[str, Any]]) -> List[Dict[str, Any]]:
        """
        Нормализует список событий для frontend таблицы
        
        Args:
            events: Список словарей с данными событий
        
        Returns:
            Список нормализованных словарей
        """
        return [DataNormalizer.normalize_event_row(event) for event in events]
    
    @staticmethod
    def validate_mapping(row: Dict[str, Any]) -> bool:
        """
        Валидирует правильность маппинга полей
        
        Returns:
            True если маппинг правильный, False если есть проблемы
        """
        issues = []
        
        # Проверка 1: lead_source не должен быть названием группы
        lead_source = row.get('lead_source')
        if lead_source and isinstance(lead_source, str):
            if lead_source in ['Admins', 'Phuket-N', 'Phuket-Ru', 'Phuket-En', 'Padthai', 'Online Sales', 'Bali']:
                issues.append(f"lead_source contains group name: '{lead_source}'")
        
        # Проверка 2: contacts_id не должен быть телефоном
        contacts_id = row.get('contacts_id')
        if contacts_id:
            contacts_id_str = str(contacts_id)
            if contacts_id_str.startswith('+') or len(contacts_id_str) > 10:
                issues.append(f"contacts_id contains phone: '{contacts_id_str}'")
        
        # Проверка 3: lead_responsible_user_group не должен быть ID
        group = row.get('lead_responsible_user_group')
        if group and isinstance(group, str) and group.isdigit():
            issues.append(f"lead_responsible_user_group contains ID: '{group}'")
        
        if issues:
            logger.error(f"❌ Mapping validation failed: {', '.join(issues)}")
            return False
        
        return True

