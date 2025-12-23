"""
AmoEventsService - Comprehensive event tracking and synchronization
Handles AmoCRM data transformation with 92 fields
Converted from TypeScript (1274 lines) to Python
"""
import os
import re
import asyncio
import time
from typing import Dict, List, Optional, Any, Callable
from datetime import datetime, timedelta
from zoneinfo import ZoneInfo
from loguru import logger
from sqlalchemy.orm import Session
from sqlalchemy import func

from app.models.amo_event import AmoEvent
from app.models.sync_state import SyncState
from app.services.amo_service import AmoService
from app.services.sqlite_utils import SQLiteBatchWriter, SQLiteQueueWriter, optimize_sqlite_for_sync, reset_sqlite_to_safe


class AmoEventsService:
    """
    Main service for event synchronization and analytics
    - Transforms AmoCRM data to events with 92 fields
    - Handles custom field mapping
    - Performs data quality checks
    - Generates analytics
    """

    def __init__(self, db: Session, amo_service: AmoService, batch_size: int = 5000, use_queue_writer: bool = True):
        self.db = db
        self.amo_service = amo_service
        self.batch_size = batch_size
        self.use_queue_writer = use_queue_writer
        self._batch_writer: Optional[SQLiteBatchWriter] = None
        self._queue_writer: Optional[Any] = None  # SQLiteQueueWriter
        
        # Caches for reference data
        self.users_cache: Dict[int, str] = {}  # user_id -> user_name
        self.users_groups_cache: Dict[int, str] = {}  # user_id -> group_name
        self.groups_cache: Dict[int, str] = {}  # group_id -> group_name
        self.statuses_cache: Dict[int, Dict[str, str]] = {}
        self.pipelines_cache: Dict[int, str] = {}
        
        # REAL custom field IDs from AmoCRM (matching TypeScript version)
        self.custom_field_mapping = {
            # UTM & Tracking (19 fields)
            'utm_source': 640833,
            'utm_medium': 640835,
            'utm_campaign': 640837,
            'utm_term': 640839,
            'utm_content': 640841,
            'utm_referrer': 640843,
            '_ym_uid': 640845,
            'referrer': 640851,
            'gclientid': 640863,
            'gclid': 640865,
            'cookies': 732029,
            
            # Lead Info (15 fields)
            'request_location': 730965,
            'partner_id': 715701,
            'comment_for_a_partner': 715711,
            'language': 722601,
            'purpose_of_purchase': 722811,
            'lead_source': 722813,
            'market': 722819,
            'preferred_areas': 722821,
            'number_of_bedrooms': 722911,
            'customer_category': 725587,
            'property_type': 726475,
            'source_details': 730861,
            'лидоруб': 732139,
            'агент': 732141,
            'check_user': 733353,
            
            # Deal Info (5 fields)
            'meeting_type': 730881,
            'deal_type': 730883,
            'decline_reason': 731123,
            'date_of_start': 731135,
            'deposit_date': 733087,
            
            # Forms & IDs (13 fields)
            'checkbox': 731125,
            'tranid': 731127,
            'formname': 731451,
            'formid': 731453,
            'referer': 731455,
            'lead_exchange': 731121,
            'куда_отправить_презентацию': 733001,
            'куда_отправить_каталог': 731571,
            'meeting_time': 733317,
            'orderid': 733003,
            'paymentid': 733005,
            'products': 733007,
            'price': 733009,
            
            # Call Center (4 fields)
            'confirmed_zoom_by_cc': 731295,
            'qualified_by_cc': 731409,
            'cc_responsible_user': 731411,
            'lead_exchange_iteration': 733351,
            
            # Status Flags (16 fields) - checkboxes
            'new_lead': 731543,
            'taken_into_work': 731545,
            'no_answer': 731547,
            'client_responded': 731549,
            'qualified': 731551,
            'meeting_is_scheduled': 731553,
            'meeting_took_place': 731555,
            'meeting_w_developer_done': 731557,
            'deposit': 731559,
            'the_first_payment_has_been_made': 731561,
            'client_goal_met': 731563,
            'aftersales_service': 731565,
            'closed_reason_assigned': 731567,
            'status_active': 731569,
            'is_test': 733315,
            'is_duplicate': 733319,
            
            # Additional (1 field)
            'quality_control': 731659,
            
            # Speed & Dates (3 fields)
            'first_message_speed': 733103,
            'first_call_speed': 733107,
            'chat_resp_speed': 733113,
            
            # Agent & Quality (1 field)
            'initial_agent': 733303,
            
            # Financial (4 fields)
            'commission': 733325,
            'cpl': 733327,
            'cpl_snapshot': 733329,
            'call_success': 733331,
        }
        
        # Status IDs (matching TypeScript)
        self.status_ids = {
            'new_lead': 62521806,
            'in_progress': 62914178,
            'qualified': 62521842,
            'meeting_scheduled': 62521850,
            'meeting_done': 62521858,
            'deposit': 62521866,
            'won': 142,
            'lost': 143,
        }
        
        logger.info("🚀 AmoEventsService initialized with real field IDs")

    async def load_reference_dictionaries(self) -> None:
        """Load reference data (users, statuses, pipelines) from AmoCRM"""
        try:
            logger.info("📚 Loading reference dictionaries from AmoCRM...")
            
            # Clear cache to ensure fresh data
            self.users_cache.clear()
            self.users_groups_cache.clear()
            self.groups_cache.clear()
            
            # Загружаем пользователей из AmoCRM API
            # ВАЖНО: Группы пользователей сохраняем в кэш для возможности поиска названия по ID
            # Группа ответственного всегда запрашивается напрямую из AmoCRM API при обработке каждого лида
            # Это соответствует логике макросов AmoCRM
            users_response = await self.amo_service.get_users()
            if users_response and '_embedded' in users_response and 'users' in users_response['_embedded']:
                users = users_response['_embedded']['users']
                groups_loaded = 0
                for user in users:
                    if not isinstance(user, dict):
                        continue
                    user_id = user.get('id')
                    user_name = user.get('name')
                    if user_id and user_name:
                        self.users_cache[user_id] = user_name
                        # Загружаем группы в кэш для возможности поиска названия по ID
                        # Это нужно на случай, если мы получим group_id вместо group_name
                        if '_embedded' in user and isinstance(user['_embedded'], dict):
                            groups = user['_embedded'].get('groups')
                            if isinstance(groups, list) and len(groups) > 0:
                                first_group = groups[0]
                                if isinstance(first_group, dict):
                                    group_name = first_group.get('name') or first_group.get('title')
                                    group_id = first_group.get('id')
                                    # Сохраняем в кэш: group_id -> group_name для поиска названия по ID
                                    if group_id and group_name:
                                        self.groups_cache[group_id] = group_name
                                        groups_loaded += 1
                                    if group_name:
                                        self.users_groups_cache[user_id] = group_name
                
                logger.info(f"✅ Loaded {len(self.users_cache)} users and {groups_loaded} groups (groups_cache: {len(self.groups_cache)} entries)")
                # Log sample groups for debugging
                if len(self.groups_cache) > 0:
                    sample_gids = list(self.groups_cache.keys())[:5]
                    for gid in sample_gids:
                        logger.debug(f"  Group {gid}: '{self.groups_cache[gid]}'")
                # Log sample users for debugging
                if len(self.users_cache) > 0:
                    sample_ids = list(self.users_cache.keys())[:3]
                    for uid in sample_ids:
                        group_name = self.users_groups_cache.get(uid, 'No group')
                        logger.debug(f"  User {uid}: {self.users_cache[uid]} (Group: {group_name})")
            
            # Clear pipelines and statuses cache
            self.pipelines_cache.clear()
            self.statuses_cache.clear()
            
            # Load pipelines and statuses
            pipelines_response = await self.amo_service.get_pipelines()
            if pipelines_response and '_embedded' in pipelines_response and 'pipelines' in pipelines_response['_embedded']:
                pipelines = pipelines_response['_embedded']['pipelines']
                for pipeline in pipelines:
                    self.pipelines_cache[pipeline['id']] = pipeline['name']
                    
                    if '_embedded' in pipeline and 'statuses' in pipeline['_embedded']:
                        statuses = pipeline['_embedded']['statuses']
                        for status in statuses:
                            # Сохраняем полную информацию о статусе для определения активности
                            self.statuses_cache[status['id']] = {
                                'name': status['name'],
                                'pipeline_name': pipeline['name'],
                                'type': status.get('type', 0),  # 0=regular, 1=won, 2=lost
                                'is_editable': status.get('is_editable', True),
                            }
                
                logger.info(f"✅ Loaded {len(self.pipelines_cache)} pipelines and {len(self.statuses_cache)} statuses")
                # Log sample for debugging
                if len(self.pipelines_cache) > 0:
                    sample_pid = list(self.pipelines_cache.keys())[0]
                    logger.debug(f"  Pipeline {sample_pid}: {self.pipelines_cache[sample_pid]}")
                if len(self.statuses_cache) > 0:
                    sample_sid = list(self.statuses_cache.keys())[0]
                    logger.debug(f"  Status {sample_sid}: {self.statuses_cache[sample_sid]['name']}")
                
        except Exception as e:
            logger.error(f"❌ Failed to load reference dictionaries: {e}")

    def get_custom_field_value(
        self,
        lead: Dict,
        field_key: str,
        field_type: str = 'text'
    ) -> Optional[Any]:
        """Extract value of custom field from lead"""
        try:
            custom_fields = lead.get('custom_fields_values')
            if not custom_fields or not isinstance(custom_fields, list):
                return None
            
            field_id = self.custom_field_mapping.get(field_key)
            if not field_id:
                return None
            
            field = next(
                (f for f in custom_fields if f and isinstance(f, dict) and f.get('field_id') == field_id),
                None
            )
            
            if not field or not isinstance(field, dict):
                return None
            
            values = field.get('values')
            if not values or not isinstance(values, list) or len(values) == 0:
                return None
            
            value = values[0].get('value') if isinstance(values[0], dict) else None
            if value is None:
                return None
            
            if field_type == 'numeric':
                try:
                    num = float(value)
                    return num if not (num != num) else None  # Check for NaN
                except (ValueError, TypeError):
                    return None
            elif field_type == 'date':
                try:
                    timestamp = int(value)
                    return timestamp
                except (ValueError, TypeError):
                    return None
            elif field_type == 'boolean':
                return value in ['1', 'true', True, 1]
            else:  # text
                if isinstance(value, bool):
                    return 'true' if value else 'false'
                return str(value) if value else None
                
        except Exception:
            return None

    def is_lead_qualified(self, lead: Dict) -> bool:
        """Determine if lead is qualified"""
        if not lead.get('status_id'):
            return False
        
        deposit_date = self.get_custom_field_value(lead, 'deposit_date', 'date')
        if deposit_date:
            return True
        
        qualified_status_ids = [
            self.status_ids['qualified'],
            self.status_ids['meeting_scheduled'],
            self.status_ids['won']
        ]
        
        try:
            status_id = lead.get('status_id')
            if status_id is None:
                return False
            return int(status_id) in qualified_status_ids
        except (ValueError, TypeError):
            return False

    def has_meeting(self, lead: Dict) -> bool:
        """Determine if lead has meeting"""
        if not lead.get('status_id'):
            return False
        
        meeting_type = self.get_custom_field_value(lead, 'meeting_type')
        if meeting_type and meeting_type not in ['none', '']:
            return True
        
        meeting_status_ids = [
            self.status_ids['meeting_scheduled'],
            50648525,
        ]
        
        try:
            status_id = lead.get('status_id')
            if status_id is None:
                return False
            return int(status_id) in meeting_status_ids
        except (ValueError, TypeError):
            return False

    def extract_utm_from_text(self, text: str) -> Dict[str, str]:
        """Extract UTM parameters from text"""
        result = {}
        if not text:
            return result
        
        try:
            pattern = r'utm_(\w+)=([^&\s]+)'
            matches = re.findall(pattern, text)
            for key, value in matches:
                result[key.lower()] = value
        except Exception:
            pass
        
        return result

    async def get_utm_from_lead(self, lead_id: int) -> Dict[str, str]:
        """Get UTM parameters from lead notes"""
        try:
            events = await self.amo_service.get_deal_events(lead_id)
            
            if not events or not isinstance(events, dict):
                logger.debug(f"⚠️  No events response for UTM extraction (lead {lead_id})")
                return {}
            
            if '_embedded' not in events:
                logger.debug(f"⚠️  No _embedded in events response (lead {lead_id})")
                return {}
            
            embedded = events.get('_embedded', {})
            if not isinstance(embedded, dict):
                logger.debug(f"⚠️  Invalid _embedded type (lead {lead_id}): {type(embedded)}")
                return {}
            
            notes = embedded.get('notes', [])
            if not isinstance(notes, list):
                logger.debug(f"⚠️  Invalid notes type (lead {lead_id}): {type(notes)}")
                return {}
            
            for event in notes:
                if not isinstance(event, dict):
                    continue
                if event.get('note_type') == 'common':
                    params = event.get('params', {})
                    if params and isinstance(params, dict):
                        text = params.get('text')
                        if text:
                            utm_data = self.extract_utm_from_text(str(text))
                    if utm_data:
                        return utm_data
            
            return {}
        except Exception as e:
            logger.debug(f"⚠️  Error extracting UTM for lead {lead_id}: {e}")
            return {}

    def get_contact_phone(self, contacts: List[Dict]) -> Optional[str]:
        """Get phone from contacts"""
        if not contacts:
            return None
        
        for contact in contacts:
            if not isinstance(contact, dict):
                continue
            custom_fields = contact.get('custom_fields_values')
            if not custom_fields or not isinstance(custom_fields, list):
                continue
            
            phone_field = next(
                (f for f in custom_fields
                 if f and isinstance(f, dict) and (
                     f.get('field_code') == 'PHONE' or
                     'phone' in f.get('field_name', '').lower() or
                     'телефон' in f.get('field_name', '').lower()
                 )),
                None
            )
            
            if phone_field and isinstance(phone_field, dict):
                values = phone_field.get('values')
                if values and isinstance(values, list) and len(values) > 0:
                    first_value = values[0]
                    if isinstance(first_value, dict):
                        return first_value.get('value')
        
        return None

    def get_all_contact_phones(self, contacts: List[Dict]) -> Optional[str]:
        """Get all phones from contacts (comma-separated string)"""
        if not contacts:
            return None
        
        phones = []
        for contact in contacts:
            if not isinstance(contact, dict):
                continue
            custom_fields = contact.get('custom_fields_values')
            if not custom_fields or not isinstance(custom_fields, list):
                continue
            
            phone_field = next(
                (f for f in custom_fields
                 if f and isinstance(f, dict) and f.get('field_code') == 'PHONE'),
                None
            )
            
            if phone_field and isinstance(phone_field, dict):
                values = phone_field.get('values')
                if values and isinstance(values, list):
                    for v in values:
                        if v and isinstance(v, dict):
                            phone_value = v.get('value')
                            if phone_value:
                                # Ensure phone is a string, not a number
                                phone_str = str(phone_value).strip()
                                if phone_str and phone_str not in phones:  # Avoid duplicates
                                    phones.append(phone_str)
        
        # Return comma-separated string, or None if no phones
        return ', '.join(phones) if phones else None

    def get_checkbox_value(self, lead: Dict, field_key: str) -> int:
        """Get checkbox value (0 or 1)"""
        value = self.get_custom_field_value(lead, field_key)
        return 1 if value in [True, 1, '1', 'true'] else 0

    def extract_from_notes(self, notes: List[Dict], field_name: str) -> Optional[str]:
        """Extract additional data from notes"""
        if not notes:
            return None
        
        for note in notes:
            if note.get('params', {}).get('text'):
                pattern = rf'{field_name}[=:]\s*([^&\s,;]+)'
                match = re.search(pattern, note['params']['text'], re.IGNORECASE)
                if match:
                    return match.group(1)
        
        return None
    
    def _determine_status_active(self, status_id: Optional[int]) -> Optional[bool]:
        """
        Определяет, является ли статус активным (не финальным)
        
        Статус считается активным если:
        - type == 0 (обычный статус, не won/lost)
        - или статус не найден в кэше (по умолчанию считаем активным)
        
        Статус НЕ активен если:
        - type == 1 (won - выигран)
        - type == 2 (lost - проигран)
        
        Args:
            status_id: ID статуса из AmoCRM
            
        Returns:
            bool: True если статус активный, False если неактивный, None если status_id отсутствует
        """
        if not status_id:
            return None
        
        status_info = self.statuses_cache.get(status_id, {})
        if not status_info:
            # Если статус не найден в кэше, по умолчанию считаем активным
            return True
        
        status_type = status_info.get('type', 0)
        # type 0 = обычный статус (активный)
        # type 1 = won (не активный - сделка закрыта успешно)
        # type 2 = lost (не активный - сделка закрыта неуспешно)
        
        # Статус активен только если type == 0
        return status_type == 0
    
    def _build_enriched_raw_json(
        self,
        lead_full_data: Dict,
        event: Dict,
        contacts: List[Dict],
        companies: List[Dict],
        notes: List[Dict],
        tasks: List[Dict],
        pipeline_id: Optional[int],
        status_id: Optional[int],
    ) -> Dict[str, Any]:
        """
        Build enriched raw_json with full AmoCRM data
        This method safely extracts and structures all available data for future analytics
        """
        from datetime import datetime
        
        # Get pipeline info if available
        pipeline_info = None
        if pipeline_id and pipeline_id in self.pipelines_cache:
            pipeline_info = {
                'id': pipeline_id,
                'name': self.pipelines_cache.get(pipeline_id),
            }
        
        # Get status info if available
        status_info = None
        if status_id and status_id in self.statuses_cache:
            status_data = self.statuses_cache.get(status_id, {})
            status_info = {
                'id': status_id,
                'name': status_data.get('name'),
                'pipeline_name': status_data.get('pipeline_name'),
            }
        
        # Get user info for responsible and creator
        users_info = {}
        responsible_user_id = lead_full_data.get('responsible_user_id')
        if responsible_user_id:
            users_info['responsible'] = {
                'id': responsible_user_id,
                'name': self.users_cache.get(responsible_user_id),
                'group': self.users_groups_cache.get(responsible_user_id),
            }
        
        event_created_by_id = event.get('created_by') or event.get('created_by_id') or responsible_user_id
        if event_created_by_id:
            users_info['event_creator'] = {
                'id': event_created_by_id,
                'name': self.users_cache.get(event_created_by_id),
                'group': self.users_groups_cache.get(event_created_by_id),
            }
        
        # Build enriched raw JSON
        enriched_raw = {
            # Full lead object with all fields from AmoCRM
            'lead': {
                **lead_full_data,  # Include all fields from AmoCRM
            },
            
            # Full event object
            'event': {
                **event,  # Include all fields from event
            },
            
            # All contacts with full data
            'contacts': contacts if contacts else [],
            
            # All companies associated with lead
            'companies': companies if companies else [],
            
            # All notes for this lead
            'notes': notes if notes else [],
            
            # All tasks for this lead
            'tasks': tasks if tasks else [],
            
            # Pipeline metadata
            'pipeline': pipeline_info,
            
            # Status metadata
            'status': status_info,
            
            # Users metadata
            'users': users_info if users_info else {},
            
            # Custom fields metadata
            'custom_fields': {
                'count': len(lead_full_data.get('custom_fields_values', [])) if lead_full_data.get('custom_fields_values') else 0,
                'values': lead_full_data.get('custom_fields_values', []),  # Full custom fields array
            },
            
            # Sync metadata
            'sync_metadata': {
                'synced_at': datetime.now().isoformat(),
                'sync_version': 1,
                'lead_updated_at': lead_full_data.get('updated_at'),
                'lead_created_at': lead_full_data.get('created_at'),
            },
        }
        
        return enriched_raw

    async def transform_amo_data_to_event(self, lead: Dict, event: Dict) -> Dict[str, Any]:
        """
        Transform AmoCRM data to event DTO
        Main data transformation logic with all 92 fields
        """
        try:
            # Validate input
            if not lead or not isinstance(lead, dict):
                raise ValueError(f"Invalid lead data: {lead}")
            if not event or not isinstance(event, dict):
                raise ValueError(f"Invalid event data: {event}")
            
            lead_id = lead.get('id')
            if not lead_id:
                raise ValueError(f"Lead ID is missing: {lead}")
            
            # Get UTM data
            utm_data = await self.get_utm_from_lead(lead_id)
            
            # Determine event type
            event_type = 'lead_updated'
            is_new_lead = False
            
            note_type = event.get('note_type', '')
            if note_type == 'call_in':
                event_type = 'call_in'
            elif note_type == 'call_out':
                event_type = 'call_out'
            elif note_type == 'common':
                event_type = 'note_added'
            elif note_type == 'lead_created':
                event_type = 'lead_added'
                is_new_lead = True
            
            # Get contacts - safely handle None/empty
            # Always fetch full contact details to get phone numbers
            contacts = []
            contact_ids = []
            try:
                # First get contact IDs from _embedded
                if lead.get('_embedded') and isinstance(lead.get('_embedded'), dict):
                    embedded_contacts = lead.get('_embedded').get('contacts', [])
                    if isinstance(embedded_contacts, list):
                        for contact in embedded_contacts:
                            if isinstance(contact, dict):
                                contact_id = contact.get('id')
                                if contact_id:
                                    contact_ids.append(contact_id)
                                # If contact already has custom_fields_values, use it
                                if contact.get('custom_fields_values'):
                                    contacts.append(contact)
                
                # If no contacts with full data, fetch lead details
                if not contacts and contact_ids:
                    lead_details = await self.amo_service.get_lead_details(lead_id)
                    if lead_details and isinstance(lead_details, dict):
                        if '_embedded' in lead_details and isinstance(lead_details['_embedded'], dict):
                            detailed_contacts = lead_details['_embedded'].get('contacts', [])
                            if isinstance(detailed_contacts, list):
                                for contact in detailed_contacts:
                                    if isinstance(contact, dict) and contact.get('custom_fields_values'):
                                        contacts.append(contact)
                
                # If still no contacts with full data, fetch each contact individually
                if not contacts and contact_ids:
                    for contact_id in contact_ids[:5]:  # Limit to 5 contacts to avoid too many requests
                        try:
                            contact_details = await self.amo_service.get_contact_details(contact_id)
                            if contact_details and isinstance(contact_details, dict):
                                contacts.append(contact_details)
                        except Exception as e:
                            logger.debug(f"Could not fetch contact {contact_id} details: {e}")
            except Exception as e:
                logger.debug(f"Could not fetch contact details for lead {lead_id}: {e}")
            
            contact_phone = self.get_contact_phone(contacts)
            all_phones = self.get_all_contact_phones(contacts)
            
            # Get first contact ID as Integer (for contacts_id field which is Integer in DB)
            # IMPORTANT: contacts_id must be Integer ID of contact, NOT phone number
            # КРИТИЧЕСКИ ВАЖНО: contacts_id должен быть числовым ID контакта из AmoCRM (например 40826301)
            # НЕ должен быть телефоном (например +66634077420)
            contacts_id_value = None
            if contacts:
                for contact in contacts:
                    if isinstance(contact, dict) and contact.get('id'):
                        try:
                            # Ensure it's an integer ID, not a phone number
                            contact_id = contact.get('id')
                            if isinstance(contact_id, (int, str)):
                                # КРИТИЧЕСКАЯ ПРОВЕРКА: Убеждаемся, что это ID, а не телефон
                                contacts_id_value = int(contact_id)
                                # Validate: contact ID should be a reasonable number (not a phone)
                                # Phone numbers are usually 10-15 digits, contact IDs are usually 6-8 digits
                                # AmoCRM contact IDs are typically 6-8 digits (like 40826301)
                                if contacts_id_value > 0 and contacts_id_value < 1000000000:  # Reasonable range for contact IDs
                                    # Дополнительная проверка: если значение выглядит как телефон (начинается с + или очень длинное), это ошибка
                                    contact_id_str = str(contact_id)
                                    if contact_id_str.startswith('+') or len(contact_id_str) > 10:
                                        logger.error(f"❌ ERROR: contacts_id contains phone number '{contact_id_str}' instead of contact ID for lead {lead_id}!")
                                        contacts_id_value = None
                                        continue
                                    logger.debug(f"✅ Valid contact_id found: {contacts_id_value} for lead {lead_id}")
                                    break  # Take first valid contact ID only
                                else:
                                    logger.warning(f"⚠️  Suspicious contact_id value: {contacts_id_value} (might be a phone number) for lead {lead_id}")
                                    contacts_id_value = None
                        except (ValueError, TypeError):
                            logger.warning(f"⚠️  Invalid contact ID: {contact.get('id')} for lead {lead_id}")
                            continue
            # Also check contact_ids from earlier extraction if no contact found
            if contacts_id_value is None and contact_ids:
                try:
                    first_id = contact_ids[0]
                    if isinstance(first_id, (int, str)):
                        contacts_id_value = int(first_id)
                        # Validate: contact ID should be a reasonable number
                        if contacts_id_value <= 0 or contacts_id_value >= 1000000000:
                            logger.warning(f"⚠️  Suspicious contact_id value: {contacts_id_value} (might be a phone number) for lead {lead_id}")
                            contacts_id_value = None
                        else:
                            # Дополнительная проверка
                            first_id_str = str(first_id)
                            if first_id_str.startswith('+') or len(first_id_str) > 10:
                                logger.error(f"❌ ERROR: contacts_id from contact_ids list contains phone number '{first_id_str}' instead of contact ID for lead {lead_id}!")
                                contacts_id_value = None
                except (ValueError, TypeError):
                    logger.warning(f"⚠️  Invalid contact ID from contact_ids list: {contact_ids[0] if contact_ids else None} for lead {lead_id}")
                    contacts_id_value = None
            
            # Get notes for additional data - safely handle None
            events_response = await self.amo_service.get_deal_events(lead_id)
            notes = []
            if events_response and isinstance(events_response, dict):
                embedded = events_response.get('_embedded', {})
                if embedded and isinstance(embedded, dict):
                    notes = embedded.get('notes', [])
                    if not isinstance(notes, list):
                        notes = []
            elif events_response is None:
                logger.debug(f"⚠️  No events response for lead {lead_id}, using empty notes")
            
            # Get companies associated with lead - for raw_json enrichment
            companies = []
            try:
                # Try to get companies from lead details
                lead_details_full = await self.amo_service.get_lead_details(lead_id)
                if lead_details_full and isinstance(lead_details_full, dict):
                    if '_embedded' in lead_details_full and isinstance(lead_details_full['_embedded'], dict):
                        embedded_companies = lead_details_full['_embedded'].get('companies', [])
                        if isinstance(embedded_companies, list):
                            companies = embedded_companies
            except Exception as e:
                logger.debug(f"Could not fetch companies for lead {lead_id}: {e}")
            
            # Get tasks for lead - for raw_json enrichment
            # ИСПРАВЛЕНО: Обрабатываем 404 и другие ошибки как нормальный кейс
            tasks = []
            try:
                tasks_response = await self.amo_service.get_tasks('leads', lead_id)
                if tasks_response and isinstance(tasks_response, list):
                    tasks = tasks_response
                    if tasks:
                        logger.debug(f"Fetched {len(tasks)} tasks for lead {lead_id}")
            except Exception as e:
                # Не логируем как ERROR - отсутствие задач это нормально
                logger.debug(f"Could not fetch tasks for lead {lead_id}: {e}")
            
            # Get full lead details for raw_json (if not already fetched)
            lead_full_data = lead
            if not lead.get('custom_fields_values') or not lead.get('_embedded'):
                try:
                    lead_details_full = await self.amo_service.get_lead_details(lead_id)
                    if lead_details_full and isinstance(lead_details_full, dict):
                        # Merge full data with current lead data
                        lead_full_data = {**lead, **lead_details_full}
                        # Preserve _embedded from both
                        if '_embedded' in lead_details_full:
                            if '_embedded' not in lead_full_data:
                                lead_full_data['_embedded'] = {}
                            lead_full_data['_embedded'].update(lead_details_full['_embedded'])
                except Exception as e:
                    logger.debug(f"Could not fetch full lead details for lead {lead_id}: {e}")
                    lead_full_data = lead
            
            # Determine statuses
            is_qualified = self.is_lead_qualified(lead)
            has_meeting = self.has_meeting(lead)
            deposit_date = self.get_custom_field_value(lead, 'deposit_date', 'date')
            has_deposit = bool(deposit_date)
            date_of_start = self.get_custom_field_value(lead, 'date_of_start', 'date')
            
            # Get financial data
            commission = self.get_custom_field_value(lead, 'commission', 'numeric')
            cpl = self.get_custom_field_value(lead, 'cpl', 'numeric')
            cpl_snapshot = self.get_custom_field_value(lead, 'cpl_snapshot', 'numeric')
            price = self.get_custom_field_value(lead, 'price', 'numeric')
            
            # Get event creator ID - AmoCRM events have 'created_by' field
            # Fallback to responsible_user_id if created_by is not available
            event_created_by_id = (
                event.get('created_by') or 
                event.get('created_by_id') or 
                event.get('created_by_user_id') or
                event.get('responsible_user_id') or 
                lead.get('responsible_user_id')
            )
            
            # Get event timestamp - AmoCRM timestamps are Unix timestamps in seconds (UTC)
            # IMPORTANT: AmoCRM interface shows the LAST UPDATE TIME (updated_at) of the deal, not the event time
            # So we use lead.updated_at as PRIMARY source to match what user sees in AmoCRM deal page
            # Priority: lead.updated_at (what AmoCRM shows) > event.created_at > lead.created_at
            event_timestamp = (
                lead.get('updated_at') or  # PRIMARY: This is what AmoCRM shows in deal interface
                event.get('created_at') or 
                lead.get('created_at') or 
                int(datetime.now().timestamp())
            )
            
            # Convert timestamp to datetime in UTC (AmoCRM stores in UTC)
            # Frontend will convert to Moscow time (UTC+3) to match AmoCRM display
            event_datetime = datetime.fromtimestamp(event_timestamp, tz=ZoneInfo('UTC'))
            
            # Note: We use lead.updated_at as primary timestamp because that's what AmoCRM shows in the deal interface
            # Timestamps are stored in UTC, frontend converts to Moscow time for display
            # This matches exactly what AmoCRM shows when you open the deal
            
            # Get user names from cache - reload if cache is empty
            if not self.users_cache:
                logger.warning("⚠️  Users cache is empty, reloading...")
                await self.load_reference_dictionaries()
            
            event_created_by_name = self.users_cache.get(event_created_by_id) if event_created_by_id else None
            lead_responsible_user_name = self.users_cache.get(lead.get('responsible_user_id')) if lead.get('responsible_user_id') else None
            
            # ВАЖНО: Получаем НАЗВАНИЕ группы ответственного пользователя ТОЛЬКО из AmoCRM API
            # НЕ используем данные из БД или кэша - только прямой запрос к /api/v4/users/{id}
            # Это соответствует логике макросов AmoCRM: {{users({{lead.responsible.id}}).group_name}}
            # КРИТИЧЕСКИ ВАЖНО: Записываем НАЗВАНИЕ группы (например "Admins"), а НЕ group_id (например 39737013)
            lead_responsible_user_group_name = None
            responsible_user_id = lead.get('responsible_user_id')
            group_id_found = None
            
            if responsible_user_id:
                try:
                    # Запрашиваем данные пользователя напрямую из AmoCRM API с параметром with=group
                    user_details = await self.amo_service.get_user_details(responsible_user_id)
                    if user_details and isinstance(user_details, dict):
                        # Вариант 1: Группа в _embedded.groups[0].name (основной способ в AmoCRM API v4)
                        if '_embedded' in user_details and isinstance(user_details['_embedded'], dict):
                            groups = user_details['_embedded'].get('groups', [])
                            if isinstance(groups, list) and len(groups) > 0:
                                first_group = groups[0]
                                if isinstance(first_group, dict):
                                    # ВАЖНО: Берем именно 'name', а не 'id'
                                    lead_responsible_user_group_name = first_group.get('name') or first_group.get('title')
                                    group_id_found = first_group.get('id')
                                    if lead_responsible_user_group_name:
                                        logger.debug(f"✅ Group name found for user {responsible_user_id}: '{lead_responsible_user_group_name}' (group_id={group_id_found})")
                        
                        # Вариант 2: Если группы нет в _embedded.groups, пробуем получить из списка всех пользователей
                        if not lead_responsible_user_group_name:
                            users_response = await self.amo_service.get_users()
                            if users_response and '_embedded' in users_response and 'users' in users_response['_embedded']:
                                users = users_response['_embedded']['users']
                                for user in users:
                                    if isinstance(user, dict) and user.get('id') == responsible_user_id:
                                        # Ищем группу в _embedded.groups пользователя
                                        if '_embedded' in user and isinstance(user['_embedded'], dict):
                                            user_groups = user['_embedded'].get('groups', [])
                                            if isinstance(user_groups, list) and len(user_groups) > 0:
                                                first_user_group = user_groups[0]
                                                if isinstance(first_user_group, dict):
                                                    # ВАЖНО: Берем именно 'name', а не 'id'
                                                    lead_responsible_user_group_name = first_user_group.get('name') or first_user_group.get('title')
                                                    group_id_found = first_user_group.get('id')
                                                    if lead_responsible_user_group_name:
                                                        logger.debug(f"✅ Group name found from users list for user {responsible_user_id}: '{lead_responsible_user_group_name}' (group_id={group_id_found})")
                                        break
                        
                        # КРИТИЧЕСКАЯ ПРОВЕРКА: Убеждаемся, что мы записали НАЗВАНИЕ, а не ID
                        if lead_responsible_user_group_name:
                            # Проверяем, что это не числовой ID
                            if str(lead_responsible_user_group_name).isdigit():
                                logger.error(f"❌ ERROR: lead_responsible_user_group contains ID '{lead_responsible_user_group_name}' instead of name for user {responsible_user_id}!")
                                # Пытаемся найти название по ID из кэша групп
                                if group_id_found and group_id_found in self.groups_cache:
                                    lead_responsible_user_group_name = self.groups_cache[group_id_found]
                                    logger.info(f"✅ Fixed: Found group name '{lead_responsible_user_group_name}' for group_id {group_id_found}")
                                else:
                                    # Если не нашли, обнуляем чтобы не записать ID
                                    logger.warning(f"⚠️  Cannot find group name for group_id {lead_responsible_user_group_name}, setting to None")
                                    lead_responsible_user_group_name = None
                            
                            # Логируем результат для проверки
                            logger.debug(f"🔍 Проверка AMO Group: lead_id={lead_id}, responsible_id={responsible_user_id}, group_id={group_id_found}, group_name='{lead_responsible_user_group_name}'")
                        else:
                            logger.warning(f"⚠️  Group name not found for user {responsible_user_id} (lead_id={lead_id})")
                            
                except Exception as e:
                    logger.error(f"❌ Error fetching user {responsible_user_id} group from AmoCRM API: {e}")
                    logger.debug(f"Exception details: {type(e).__name__}: {str(e)}")
            
            # Обработка предыдущего ответственного (previous_responsible_user_id)
            # Соответствует макросу AmoCRM: {{lead.previousResponsibleId}} и {{users({{lead.previousResponsibleId}}).name}}
            previous_responsible_user_id = lead.get('previous_responsible_user_id') or lead.get('previousResponsibleId')
            previous_responsible_user_name = None
            previous_responsible_user_group_name = None
            if previous_responsible_user_id:
                try:
                    # Получаем данные предыдущего ответственного из AmoCRM API
                    previous_user_details = await self.amo_service.get_user_details(previous_responsible_user_id)
                    if previous_user_details and isinstance(previous_user_details, dict):
                        previous_responsible_user_name = previous_user_details.get('name')
                        # Получаем группу предыдущего ответственного
                        if '_embedded' in previous_user_details and isinstance(previous_user_details['_embedded'], dict):
                            prev_groups = previous_user_details['_embedded'].get('groups', [])
                            if isinstance(prev_groups, list) and len(prev_groups) > 0:
                                first_prev_group = prev_groups[0]
                                if isinstance(first_prev_group, dict):
                                    previous_responsible_user_group_name = first_prev_group.get('name') or first_prev_group.get('title')
                except Exception as e:
                    logger.debug(f"Could not fetch previous responsible user {previous_responsible_user_id} from AmoCRM API: {e}")
            
            # Log if user name not found (for debugging)
            if event_created_by_id and not event_created_by_name:
                cache_size = len(self.users_cache) if self.users_cache else 0
                logger.warning(f"⚠️  User name not found for event_created_by_id={event_created_by_id} (cache has {cache_size} users)")
            if lead.get('responsible_user_id') and not lead_responsible_user_name:
                cache_size = len(self.users_cache) if self.users_cache else 0
                logger.warning(f"⚠️  User name not found for lead_responsible_user_id={lead.get('responsible_user_id')} (cache has {cache_size} users)")
            
            # Build event DTO
            event_dto = {
                'event_id': f"lead_{lead_id}_{event.get('id', int(datetime.now().timestamp()))}_{event_type}",
                
                # Core metadata
                'date_created': event_datetime,
                'event_created_at': event_timestamp,
                'event_type': event_type,
                'event_created_by_id': event_created_by_id,
                'event_created_by_name': event_created_by_name,
                
                # Lead context
                'lead_id': lead_id,
                'lead_url': f"https://{os.getenv('AMOCRM_BASE_DOMAIN', 'ibgpropertyhkt.amocrm.ru')}/leads/detail/{lead_id}",
                'lead_created_at': lead.get('created_at'),
                'lead_updated_at': lead.get('updated_at'),
                'lead_responsible_user_name': lead_responsible_user_name,
                # КРИТИЧЕСКИ ВАЖНО: Записываем НАЗВАНИЕ группы (например "Admins"), а НЕ group_id (например 39737013)
                # Это соответствует макросу AmoCRM: {{users({{lead.responsible.id}}).group_name}}
                'lead_responsible_user_group': lead_responsible_user_group_name if lead_responsible_user_group_name and not str(lead_responsible_user_group_name).isdigit() else None,  # Получено напрямую из AmoCRM API
                'lead_pipeline_name': self.pipelines_cache.get(lead.get('pipeline_id')) if lead.get('pipeline_id') else None,
                'lead_status_name': self.statuses_cache.get(lead.get('status_id'), {}).get('name') if lead.get('status_id') else None,
                
                # LEAD BASIC INFO
                'lead_name': lead.get('name'),
                # ИСПРАВЛЕНО: lead_status_active должен быть Boolean (True/False), а не строкой
                # Определяем активность статуса: статус активен если он не финальный (не won/lost)
                # Название статуса сохраняется в lead_status_name
                'lead_status_active': self._determine_status_active(lead.get('status_id')),
                'lead_responsible_user_id': lead.get('responsible_user_id'),
                'lead_pipeline_id': lead.get('pipeline_id'),
                'lead_status_id': lead.get('status_id'),
                'event_old_status_id': event.get('value_before', {}).get('status_id'),
                
                # LEAD CUSTOM FIELDS
                'lead_request_location': self.get_custom_field_value(lead, 'request_location'),
                'lead_customer_category': self.get_custom_field_value(lead, 'customer_category'),
                'lead_lead_source': self.get_custom_field_value(lead, 'lead_source'),
                'lead_source': self.get_custom_field_value(lead, 'lead_source'),  # Для статистики (дубликат для фронтенда)
                'lead_source_details': self.get_custom_field_value(lead, 'source_details'),
                'lead_language': self.get_custom_field_value(lead, 'language'),
                'lead_meeting': self.get_custom_field_value(lead, 'meeting_type'),
                'lead_deal_type': self.get_custom_field_value(lead, 'deal_type'),
                'lead_decline_reason': self.get_custom_field_value(lead, 'decline_reason'),
                'lead_date_of_deposit': deposit_date,
                'lead_date_of_start': date_of_start,
                'lead_partner_id': self.get_custom_field_value(lead, 'partner_id'),
                
                # PROPERTY INFO
                'lead_market_request': self.get_custom_field_value(lead, 'market'),
                'lead_property_type': self.get_custom_field_value(lead, 'property_type'),
                'lead_purpose_of_purchase': self.get_custom_field_value(lead, 'purpose_of_purchase'),
                'lead_number_of_bedrooms': self.get_custom_field_value(lead, 'number_of_bedrooms'),
                'lead_preferred_areas': self.get_custom_field_value(lead, 'preferred_areas'),
                'lead_price': price,
                
                # ADDITIONAL INFO (Russian fields)
                'lead_лидоруб': self.get_custom_field_value(lead, 'лидоруб'),
                'lead_агент': self.get_custom_field_value(lead, 'агент'),
                'lead_check_user': self.get_custom_field_value(lead, 'check_user'),
                'lead_comment_for_a_partner': self.get_custom_field_value(lead, 'comment_for_a_partner'),
                'lead_quality_control': self.get_custom_field_value(lead, 'quality_control'),
                
                # SPEED METRICS
                'lead_first_call_speed': self.get_custom_field_value(lead, 'first_call_speed', 'numeric'),
                'lead_first_message_speed': self.get_custom_field_value(lead, 'first_message_speed', 'numeric'),
                'lead_chat_resp_speed': self.get_custom_field_value(lead, 'chat_resp_speed', 'numeric'),
                
                # STATUS FLAGS (checkboxes)
                'lead_new_lead': self.get_checkbox_value(lead, 'new_lead') == 1 or is_new_lead,
                'lead_taken_into_work': self.get_checkbox_value(lead, 'taken_into_work') == 1,
                'lead_no_answer': self.get_checkbox_value(lead, 'no_answer') == 1,
                'lead_client_responded': self.get_checkbox_value(lead, 'client_responded') == 1,
                'lead_qualified': self.get_checkbox_value(lead, 'qualified'),
                'lead_meeting_is_scheduled': self.get_checkbox_value(lead, 'meeting_is_scheduled'),
                'lead_meeting_took_place': self.get_checkbox_value(lead, 'meeting_took_place'),
                'lead_meeting_w_developer_done': self.get_checkbox_value(lead, 'meeting_w_developer_done'),
                'lead_deposit': self.get_checkbox_value(lead, 'deposit'),
                'lead_the_first_payment_has_been_made': self.get_checkbox_value(lead, 'the_first_payment_has_been_made'),
                'lead_client_goal_met': self.get_checkbox_value(lead, 'client_goal_met') == 1,
                'lead_after_sales_service': self.get_checkbox_value(lead, 'aftersales_service') == 1,
                'lead_closed_reason_assigned': 'Yes' if self.get_checkbox_value(lead, 'closed_reason_assigned') == 1 else None,
                
                # UTM & TRACKING
                'lead_utm_source': self.get_custom_field_value(lead, 'utm_source') or utm_data.get('source'),
                'lead_utm_medium': self.get_custom_field_value(lead, 'utm_medium') or utm_data.get('medium'),
                'lead_utm_campaign': self.get_custom_field_value(lead, 'utm_campaign') or utm_data.get('campaign'),
                'lead_utm_term': self.get_custom_field_value(lead, 'utm_term') or utm_data.get('term'),
                'lead_utm_content': self.get_custom_field_value(lead, 'utm_content') or utm_data.get('content'),
                'lead_utm_referrer': self.get_custom_field_value(lead, 'utm_referrer') or utm_data.get('referrer'),
                'lead_ym_uid': self.get_custom_field_value(lead, '_ym_uid') or self.extract_from_notes(notes, '_ym_uid'),
                'lead_cookies': self.get_custom_field_value(lead, 'cookies'),
                'lead_referer': self.get_custom_field_value(lead, 'referer'),
                'lead_referrer': self.get_custom_field_value(lead, 'referrer'),
                'lead_gclientid': self.get_custom_field_value(lead, 'gclientid'),
                'lead_gclid': self.get_custom_field_value(lead, 'gclid'),
                
                # AGENTS & CALL CENTER
                'lead_initial_agent': self.get_custom_field_value(lead, 'initial_agent'),
                'lead_lead_exchange': self.get_custom_field_value(lead, 'lead_exchange'),
                'lead_lead_exchange_iteration': self.get_custom_field_value(lead, 'lead_exchange_iteration'),
                'lead_qualified_by_cc': self.get_custom_field_value(lead, 'qualified_by_cc'),
                'lead_cc_responsible_user': self.get_custom_field_value(lead, 'cc_responsible_user'),
                'lead_confirmed_zoom_by_cc': self.get_custom_field_value(lead, 'confirmed_zoom_by_cc'),
                
                # FORMS & TRACKING
                'lead_checkbox': self.get_custom_field_value(lead, 'checkbox'),
                'lead_tranid': self.get_custom_field_value(lead, 'tranid'),
                'lead_meeting_time': self.get_custom_field_value(lead, 'meeting_time'),
                'lead_formname': self.get_custom_field_value(lead, 'formname'),
                'lead_formid': self.get_custom_field_value(lead, 'formid'),
                'lead_куда_отправить_презентацию': self.get_custom_field_value(lead, 'куда_отправить_презентацию'),
                'lead_куда_отправить_каталог': self.get_custom_field_value(lead, 'куда_отправить_каталог'),
                'lead_orderid': self.get_custom_field_value(lead, 'orderid'),
                'lead_paymentid': self.get_custom_field_value(lead, 'paymentid'),
                'lead_products': self.get_custom_field_value(lead, 'products'),
                
                # CONTACTS
                'contacts_id': contacts_id_value,  # Integer - first contact ID
                'contacts_phones': all_phones or contact_phone,  # String - phone numbers
                
                # FINANCIAL
                'commission': commission,
                'cpl': cpl,
                'cpl_snapshot': cpl_snapshot,
                'call_success': self.get_custom_field_value(lead, 'call_success'),
                
                # QUALITY & TEST FLAGS
                'lead_is_test': self.get_checkbox_value(lead, 'is_test') == 1,
                'lead_is_duplicate': self.get_checkbox_value(lead, 'is_duplicate') == 1,
                
                # SYSTEM - ENRICHED RAW JSON with full AmoCRM data
                'raw': self._build_enriched_raw_json(
                    lead_full_data=lead_full_data,
                    event=event,
                    contacts=contacts,
                    companies=companies,
                    notes=notes,
                    tasks=tasks,
                    pipeline_id=lead.get('pipeline_id'),
                    status_id=lead.get('status_id'),
                ),
            }
            
            # ДИАГНОСТИКА: Логируем сырые данные из БД/CRM и итоговый объект для проверки маппинга
            # Логируем для первых 2 сделок (чтобы проверить маппинг, но не засорять лог)
            if not hasattr(self, '_diagnostic_counter'):
                self._diagnostic_counter = 0
            
            if self._diagnostic_counter < 2:
                logger.info(f"🔍 DIAGNOSTIC [{self._diagnostic_counter + 1}]: RAW DB/CRM DATA", {
                    "lead_id": lead_id,
                    "db_lead_source": self.get_custom_field_value(lead, 'lead_source'),
                    "db_group_name": lead_responsible_user_group_name,
                    "db_group_id": group_id_found,
                    "db_contacts_id": contacts_id_value,
                    "db_contacts_phones": all_phones or contact_phone,
                    "db_lead_status_name": self.statuses_cache.get(lead.get('status_id'), {}).get('name') if lead.get('status_id') else None,
                    "db_lead_status_active": self._determine_status_active(lead.get('status_id')),
                    "db_lead_status_id": lead.get('status_id'),
                    "db_lead_name": lead.get('name'),
                })
                logger.info(f"🔍 DIAGNOSTIC [{self._diagnostic_counter + 1}]: API ROW (итоговый объект для фронтенда)", {
                    "lead_id": event_dto.get('lead_id'),
                    "lead_source": event_dto.get('lead_source'),
                    "lead_responsible_user_group": event_dto.get('lead_responsible_user_group'),
                    "contacts_id": event_dto.get('contacts_id'),
                    "contacts_phones": event_dto.get('contacts_phones'),
                    "lead_status_active": event_dto.get('lead_status_active'),
                    "lead_status_name": event_dto.get('lead_status_name'),
                    "lead_name": event_dto.get('lead_name'),
                })
                logger.info(f"✅ DIAGNOSTIC [{self._diagnostic_counter + 1}]: Проверка маппинга: lead_id={lead_id}, lead_source='{event_dto.get('lead_source')}', group_name='{event_dto.get('lead_responsible_user_group')}', contacts_id={event_dto.get('contacts_id')}, phones={event_dto.get('contacts_phones')}, lead_status_active={event_dto.get('lead_status_active')}, lead_status_name='{event_dto.get('lead_status_name')}', lead_name='{event_dto.get('lead_name')}'")
                self._diagnostic_counter += 1
            
            return event_dto
            
        except Exception as e:
            lead_id_str = str(lead.get('id', 'unknown')) if lead and isinstance(lead, dict) else 'None'
            logger.error(f"❌ Error transforming lead {lead_id_str}: {e}", exc_info=True)
            # Don't raise - return empty dict to prevent breaking the sync
            # The calling code will handle empty dicts gracefully
            return {}

    async def save_event(self, event_dto: Dict[str, Any], use_batch: bool = True) -> None:
        """
        Save event to database (upsert) with conflict handling
        Can use batch/queue writer for better performance during sync
        """
        # Validate event_id
        if not event_dto.get('event_id'):
            logger.warning(f"⚠️  Event without event_id, skipping: {event_dto}")
            return
        
        # Don't remove None values - we want to update fields even if they're None
        # This ensures that empty names/pipelines/statuses get updated
        clean_data = {k: v for k, v in event_dto.items() if k != 'raw'}  # Keep None values, exclude raw JSON
        
        # КРИТИЧЕСКАЯ ЗАЩИТА: Гарантируем, что lead_status_active всегда bool
        # Это последняя линия обороны на случай, если где-то ещё осталась строка
        if "lead_status_active" in clean_data:
            value = clean_data["lead_status_active"]
            if not isinstance(value, bool):
                # Если это не bool, пытаемся преобразовать
                if value is None:
                    clean_data["lead_status_active"] = None
                elif isinstance(value, (int, float)) and value in (0, 1):
                    clean_data["lead_status_active"] = bool(value)
                elif isinstance(value, str):
                    # Строка "True", "true", "1" → True, остальное → False
                    clean_data["lead_status_active"] = value.lower() in ("true", "1", "yes")
                else:
                    # Любое другое значение → False
                    logger.warning(f"⚠️  Invalid lead_status_active value: {value} (type: {type(value)}), setting to False")
                    clean_data["lead_status_active"] = False
        
        def _do_save():
            """Inner function to perform the actual save operation"""
            # Check if event exists
            existing_event = self.db.query(AmoEvent).filter(
                AmoEvent.event_id == event_dto['event_id']
            ).first()
            
            if existing_event:
                # Update ALL fields, including None values for reference data
                # This ensures names, pipelines, statuses are always updated
                for key, value in clean_data.items():
                    if hasattr(existing_event, key):
                        # Дополнительная защита при установке значения
                        if key == "lead_status_active" and not isinstance(value, bool) and value is not None:
                            value = bool(value) if isinstance(value, (int, float)) else False
                        setattr(existing_event, key, value)
            else:
                # Create new event
                # Дополнительная защита при создании нового события
                if "lead_status_active" in clean_data and not isinstance(clean_data["lead_status_active"], bool) and clean_data["lead_status_active"] is not None:
                    clean_data["lead_status_active"] = False
                new_event = AmoEvent(**clean_data)
                self.db.add(new_event)
        
        if use_batch:
            # Use existing writer if available, otherwise create new one
            if self.use_queue_writer and self._queue_writer:
                writer = self._queue_writer
            elif not self.use_queue_writer and self._batch_writer:
                writer = self._batch_writer
            else:
                # Create writer on first use
                if self.use_queue_writer:
                    writer = SQLiteQueueWriter(
                        db=self.db,
                        batch_size=self.batch_size,
                        commit_interval_sec=1.0
                    )
                    self._queue_writer = writer
                    # Note: start() will be called in sync_events_for_period
                else:
                    writer = SQLiteBatchWriter(
                        db=self.db,
                        batch_size=self.batch_size
                    )
                    self._batch_writer = writer
            
            if isinstance(writer, SQLiteQueueWriter):
                # Use queue writer (async)
                await writer.add(_do_save)
            elif writer:
                # Use batch writer (sync)
                try:
                    writer.add(_do_save)
                except Exception as e:
                    # If batch fails, fall back to immediate save
                    logger.warning(f"⚠️  Batch save failed, falling back to immediate save: {e}")
                    use_batch = False
            else:
                use_batch = False
        
        if not use_batch:
            # Immediate save (original logic with retry)
            try:
                _do_save()
                self.db.commit()
                logger.debug(f"✅ Saved event {event_dto['event_id']} for lead {event_dto.get('lead_id')}")
                
            except Exception as e:
                # Handle unique constraint violations (race conditions)
                error_str = str(e).lower()
                if 'unique' in error_str or 'duplicate' in error_str or 'integrity' in error_str:
                    # Race condition - another process created the event
                    logger.debug(f"Event {event_dto.get('event_id')} already exists (race condition), updating...")
                    self.db.rollback()
                    
                    # Retry with update
                    try:
                        existing_event = self.db.query(AmoEvent).filter(
                            AmoEvent.event_id == event_dto['event_id']
                        ).first()
                        
                        if existing_event:
                            for key, value in clean_data.items():
                                if hasattr(existing_event, key):
                                    if key == "lead_status_active" and not isinstance(value, bool) and value is not None:
                                        value = bool(value) if isinstance(value, (int, float)) else False
                                    setattr(existing_event, key, value)
                            self.db.commit()
                            logger.debug(f"Updated event {event_dto['event_id']} after conflict")
                        else:
                            logger.debug(f"Event {event_dto['event_id']} disappeared after conflict (normal in concurrent sync)")
                    except Exception as retry_error:
                        logger.error(f"❌ Error retrying save for event {event_dto.get('event_id')}: {retry_error}")
                        self.db.rollback()
                else:
                    logger.error(f"❌ Error saving event {event_dto.get('event_id')}: {e}")
                    self.db.rollback()
                    # Don't break sync for one error

    async def sync_events_for_period(
        self,
        start_date: datetime,
        end_date: datetime,
        sync_name: str = "amo_events_period",
        reset_checkpoint: bool = False,
        checkpoint_interval: int = 100,
        progress_callback: Optional[Callable[[Dict], None]] = None,
        full_sync: bool = False
    ) -> Dict[str, int]:
        """
        Synchronize events for a date range with checkpoint support
        Returns total events processed
        
        Args:
            start_date: Start date for sync
            end_date: End date for sync
            sync_name: Unique name for this sync operation
            reset_checkpoint: If True, start from beginning (ignore checkpoint)
            checkpoint_interval: Save checkpoint every N events
        """
        logger.info(f"📅 Starting sync from {start_date} to {end_date}")
        
        # Apply SQLite optimizations for sync
        optimize_sqlite_for_sync(self.db)
        
        try:
            # Load checkpoint
            checkpoint = self._load_checkpoint(sync_name, reset=reset_checkpoint)
            actual_start_date = start_date
            
            # Log checkpoint status
            if reset_checkpoint:
                logger.info(f"🔄 [{sync_name}] Starting sync with reset=true, checkpoint=NONE, period={start_date.date()} to {end_date.date()}")
            elif checkpoint and checkpoint.get('last_updated_at'):
                logger.info(f"📌 [{sync_name}] Resuming from checkpoint: {checkpoint['last_updated_at']}, period={start_date.date()} to {end_date.date()}")
            else:
                logger.info(f"🆕 [{sync_name}] Starting sync with checkpoint=NONE, period={start_date.date()} to {end_date.date()}")
            if checkpoint and checkpoint.get('last_updated_at'):
                # Resume from checkpoint
                checkpoint_date = checkpoint['last_updated_at']
                if isinstance(checkpoint_date, datetime):
                    actual_start_date = checkpoint_date
                    logger.info(f"📌 Resuming from checkpoint: {checkpoint_date}")
                else:
                    logger.warning(f"⚠️  Invalid checkpoint date format: {checkpoint_date}")
            
            # Ensure reference dictionaries are loaded
            if not self.users_cache or not self.pipelines_cache:
                logger.info("📚 Reference dictionaries not loaded, loading now...")
                await self.load_reference_dictionaries()
            
            # Initialize batch writer for efficient commits
            if self.use_queue_writer:
                batch_writer = SQLiteQueueWriter(
                    db=self.db,
                    batch_size=self.batch_size,
                    commit_interval_sec=1.0
                )
                await batch_writer.start()
                writer_task = batch_writer._writer_task
            else:
                batch_writer = SQLiteBatchWriter(
                    db=self.db,
                    batch_size=self.batch_size
                )
                writer_task = None
            
            # Get leads based on sync mode
            if full_sync:
                # FULL SYNC: Get ALL leads without any date filtering
                logger.info("📥 FULL SYNC MODE: Fetching ALL leads from AmoCRM (no date filters)...")
                leads = await self.amo_service.get_all_leads()
            else:
                # Date range sync: Try to get leads with date filter
                logger.info("📥 Attempting to fetch leads from AmoCRM with date filter...")
                leads = await self.amo_service.get_deals_in_date_range(actual_start_date, end_date)
                
                # If no leads found with date filter, try getting recent leads without date filter
                if not leads or len(leads) == 0:
                    logger.warning("⚠️  No leads found for the period, trying to get recent leads...")
                    # Try getting last 1200 leads as fallback - this method is more reliable
                    recent_leads = await self.amo_service.get_last_1200_leads()
                    if recent_leads and len(recent_leads) > 0:
                        logger.info(f"✅ Found {len(recent_leads)} recent leads, using them for sync")
                        # Filter by date range if needed
                        if actual_start_date and end_date:
                            filtered_leads = []
                            for lead in recent_leads:
                                lead_updated = lead.get('updated_at') or lead.get('created_at')
                                if lead_updated:
                                    lead_date = datetime.fromtimestamp(lead_updated, tz=ZoneInfo('UTC'))
                                    if actual_start_date <= lead_date <= end_date:
                                        filtered_leads.append(lead)
                            if filtered_leads:
                                logger.info(f"✅ Filtered to {len(filtered_leads)} leads in date range")
                                leads = filtered_leads
                            else:
                                logger.info(f"✅ Using all {len(recent_leads)} recent leads (date filter returned 0)")
                                leads = recent_leads
                        else:
                            leads = recent_leads
                    else:
                        logger.warning("⚠️  No leads found even with fallback method")
                        return {'total': 0, 'new': 0, 'updated': 0}
            
            if not leads or len(leads) == 0:
                logger.warning("⚠️  No leads found for the period")
                return {'total': 0, 'new': 0, 'updated': 0}
            
            if not isinstance(leads, list):
                logger.error(f"❌ Invalid leads data type: {type(leads)}, expected list")
                return {'total': 0, 'new': 0, 'updated': 0}
            
            logger.info(f"📦 Found {len(leads)} leads to process")
            
            new_events = 0
            processed_leads = 0
            errors = 0
            start_time = time.time()
            last_progress_log_time = start_time
            last_db_count_time = start_time
            last_processed_leads_count = 0
            last_processed_leads_change_time = start_time
            initial_db_events = None
            
            for i, lead in enumerate(leads):
                try:
                    # Validate lead
                    if not lead or not isinstance(lead, dict):
                        logger.warning(f"⚠️  Invalid lead at index {i}: {type(lead)}")
                        continue
                    
                    lead_id = lead.get('id')
                    if not lead_id:
                        logger.warning(f"⚠️  Lead at index {i} has no ID: {lead}")
                        continue
                    
                    # Get events for this lead
                    events_response = await self.amo_service.get_deal_events(lead_id)
                    events = []
                    if events_response and isinstance(events_response, dict):
                        embedded = events_response.get('_embedded', {})
                        if embedded and isinstance(embedded, dict):
                            events = embedded.get('notes', [])
                            if not isinstance(events, list):
                                events = []
                    # If events_response is None or empty dict, it means no notes (204 response)
                    # This is normal - we'll still create an event from the lead data
                    
                    # Always create at least one event from lead data to ensure all data is saved
                    # This ensures we capture all lead information even if there are no notes
                    has_processed_events = False
                    
                    if events:
                        # Process all note events
                        for event in events:
                            if not event or not isinstance(event, dict):
                                logger.warning(f"⚠️  Invalid event for lead {lead_id}: {type(event)}")
                                continue
                            try:
                                event_dto = await self.transform_amo_data_to_event(lead, event)
                                if event_dto and event_dto.get('event_id'):  # Only save if transformation succeeded
                                    await self.save_event(event_dto, use_batch=True)
                                    new_events += 1
                                    has_processed_events = True
                                else:
                                    logger.debug(f"⚠️  Empty event_dto for event (lead {lead_id})")
                            except Exception as e:
                                errors += 1
                                logger.error(f"❌ Error processing event for lead {lead_id}: {e}", exc_info=True)
                    
                    # Always create a lead_updated event to ensure all lead data is captured
                    # This is the main event that contains all lead information
                    lead_timestamp = lead.get('updated_at') or lead.get('created_at') or int(time.time())
                    lead_event = {
                        'id': lead_id * 1000000 + int(lead_timestamp),
                        'created_at': lead_timestamp,
                        'note_type': 'lead_updated',
                        'responsible_user_id': lead.get('responsible_user_id'),
                        'created_by': lead.get('responsible_user_id'),
                    }
                    
                    try:
                        lead_event_dto = await self.transform_amo_data_to_event(lead, lead_event)
                        if lead_event_dto and lead_event_dto.get('event_id'):  # Only save if transformation succeeded
                            await self.save_event(lead_event_dto, use_batch=True)
                            new_events += 1
                        else:
                            logger.warning(f"⚠️  Empty event_dto for lead_updated (lead {lead_id}) - lead data may be missing")
                    except Exception as e:
                        errors += 1
                        logger.error(f"❌ Error processing lead_updated for lead {lead_id}: {e}", exc_info=True)
                    
                    processed_leads += 1
                    
                    current_time = time.time()
                    time_since_last_progress = current_time - last_progress_log_time
                    time_since_last_db_count = current_time - last_db_count_time
                    
                    # Progress logging every 30 seconds
                    should_log_progress = time_since_last_progress >= 30.0
                    # DB counts every 60 seconds
                    should_log_db_counts = time_since_last_db_count >= 60.0
                    
                    # Stall detection: if no progress for 2 minutes
                    if processed_leads > last_processed_leads_count:
                        # Progress made - reset stall timer
                        last_processed_leads_change_time = current_time
                        last_processed_leads_count = processed_leads
                    elif current_time - last_processed_leads_change_time >= 120.0:  # 2 minutes without progress
                        logger.warning(f"⚠️  STALL DETECTED: No progress for 2 minutes. processed_leads={processed_leads}, inflight={self.amo_service.rate_limiter.get_stats().get('inflight_requests', 0)}, queue_size={batch_writer.get_stats().get('queue_size', 0) if isinstance(batch_writer, SQLiteQueueWriter) else 0}")
                        # Restart HTTP client if possible
                        try:
                            await self.amo_service.close()
                            logger.info("🔄 HTTP client restarted due to stall")
                        except:
                            pass
                        # Reset stall timer after action
                        last_processed_leads_change_time = current_time
                    
                    # Progress logging and checkpoint (every checkpoint_interval OR every 30 seconds)
                    if processed_leads % checkpoint_interval == 0 or should_log_progress:
                        elapsed = time.time() - start_time
                        rate = processed_leads / elapsed if elapsed > 0 else 0
                        batch_stats = batch_writer.get_stats()
                        rate_limiter_stats = self.amo_service.rate_limiter.get_stats()
                        
                        # Format stats
                        queue_info = ""
                        if isinstance(batch_writer, SQLiteQueueWriter):
                            queue_info = f", Queue: {batch_stats.get('queue_size', 0)} ops"
                        
                        logger.info(
                            f"📊 Progress: {processed_leads}/{len(leads)} leads, "
                            f"{new_events} events, {errors} errors | "
                            f"Speed: {rate:.1f} leads/s, SQLite: {batch_stats.get('operations_per_second', 0):.1f} ops/s | "
                            f"API: {rate_limiter_stats.get('actual_rps', 0):.1f}/{rate_limiter_stats.get('target_rps', 50)} rps, "
                            f"inflight: {rate_limiter_stats.get('inflight_requests', 0)}{queue_info}"
                        )
                        
                        # Update progress callback
                        if progress_callback:
                            lead_updated_at = lead.get('updated_at')
                            checkpoint_iso = None
                            if lead_updated_at:
                                checkpoint_date = datetime.fromtimestamp(lead_updated_at)
                                checkpoint_iso = checkpoint_date.isoformat()
                            progress_callback({
                                "processed_leads": processed_leads,
                                "new_events": new_events,
                                "saved_events": batch_stats.get('total_committed', new_events),
                                "errors": errors,
                                "last_checkpoint": checkpoint_iso
                            })
                        
                        if should_log_progress:
                            last_progress_log_time = current_time
                        
                        # Save checkpoint ONLY after successful batch commit
                        # Checkpoint is saved after we've processed N leads, ensuring data is committed
                        if processed_leads % checkpoint_interval == 0:
                            lead_updated_at = lead.get('updated_at')
                            if lead_updated_at:
                                checkpoint_date = datetime.fromtimestamp(lead_updated_at)
                                # Ensure writer has committed before saving checkpoint
                                if isinstance(batch_writer, SQLiteQueueWriter):
                                    # For queue writer, checkpoint is safe - writer commits in background
                                    self._save_checkpoint(sync_name, last_updated_at=checkpoint_date)
                                else:
                                    # For batch writer, ensure flush before checkpoint
                                    batch_writer.flush()
                                    self._save_checkpoint(sync_name, last_updated_at=checkpoint_date)
                    
                    # DB counts every 60 seconds
                    if should_log_db_counts:
                        try:
                            db_events_count = self.db.query(func.count(AmoEvent.id)).scalar()
                            db_leads_count = self.db.query(func.count(func.distinct(AmoEvent.lead_id))).filter(AmoEvent.lead_id.isnot(None)).scalar()
                            if initial_db_events is None:
                                initial_db_events = db_events_count
                            growth = db_events_count - initial_db_events
                            logger.info(f"📈 DB Counts: {db_events_count} events, {db_leads_count} unique leads (growth: +{growth} events since sync start)")
                            last_db_count_time = current_time
                        except Exception as e:
                            logger.warning(f"⚠️  Failed to get DB counts: {e}")
                    
                except Exception as e:
                    errors += 1
                    logger.error(f"❌ Error processing lead {lead.get('id')}: {e}")
            
            # Flush remaining batch operations
            if isinstance(batch_writer, SQLiteQueueWriter):
                await batch_writer.stop()
                if writer_task:
                    await writer_task
            else:
                remaining = batch_writer.flush()
                if remaining > 0:
                    logger.debug(f"Flushed {remaining} remaining operations")
            
            # Final checkpoint
            if leads:
                last_lead = leads[-1]
                last_updated_at = last_lead.get('updated_at')
                if last_updated_at:
                    checkpoint_date = datetime.fromtimestamp(last_updated_at)
                    self._save_checkpoint(sync_name, last_updated_at=checkpoint_date)
            
            elapsed = time.time() - start_time
            
            # Final progress callback
            if progress_callback:
                progress_callback({
                    "processed_leads": processed_leads,
                    "new_events": new_events,
                    "saved_events": new_events,
                    "errors": errors
                })
            
            # Final DB check
            try:
                db_events_count = self.db.query(func.count(AmoEvent.id)).scalar()
                db_leads_count = self.db.query(func.count(func.distinct(AmoEvent.lead_id))).filter(AmoEvent.lead_id.isnot(None)).scalar()
                logger.info(
                    f"✅ [{sync_name}] Sync completed. Total: {new_events} events from {processed_leads} leads "
                    f"({errors} errors) in {elapsed:.1f}s | Final DB: {db_events_count} events, {db_leads_count} leads"
                )
            except Exception as e:
                logger.warning(f"⚠️  [{sync_name}] Failed to get final DB counts: {e}")
                logger.info(
                    f"✅ [{sync_name}] Sync completed. Total: {new_events} events from {processed_leads} leads "
                    f"({errors} errors) in {elapsed:.1f}s"
                )
            
            return {'total': new_events, 'new': new_events, 'updated': 0, 'errors': errors}
            
        except Exception as e:
            logger.error(f"❌ Error in sync_events_for_period: {e}", exc_info=True)
            raise
        finally:
            # Reset SQLite to safe defaults
            reset_sqlite_to_safe(self.db)
            # Close batch writer
            if self._queue_writer:
                await self._queue_writer.stop()
                self._queue_writer = None
            elif self._batch_writer:
                self._batch_writer.flush()
                self._batch_writer = None

    def _load_checkpoint(self, sync_name: str, reset: bool = False) -> Optional[Dict]:
        """
        Load sync checkpoint from database.
        
        Args:
            sync_name: Unique identifier for sync operation
            reset: If True, delete checkpoint and return None
            
        Returns:
            Dict with 'last_updated_at' and 'last_cursor' keys, or None if no checkpoint exists
        """
        try:
            if reset:
                # Delete checkpoint if reset requested (only sync_state, NOT data)
                checkpoint = self.db.query(SyncState).filter(SyncState.sync_name == sync_name).first()
                if checkpoint:
                    self.db.delete(checkpoint)
                    self.db.commit()
                    logger.info(f"🔄 Checkpoint reset for {sync_name} (data preserved)")
                return None
            
            checkpoint = self.db.query(SyncState).filter(SyncState.sync_name == sync_name).first()
            if checkpoint:
                return {
                    'last_updated_at': checkpoint.last_updated_at,
                    'last_cursor': checkpoint.last_cursor
                }
            return None
        except Exception as e:
            logger.warning(f"⚠️  Failed to load checkpoint for {sync_name}: {e}")
            # Fallback: start from beginning if checkpoint load fails
            return None

    def _save_checkpoint(self, sync_name: str, last_updated_at: Optional[datetime] = None, last_cursor: Optional[str] = None) -> None:
        """
        Save sync checkpoint to database.
        
        IMPORTANT: Only call this after successful data commit to ensure checkpoint doesn't skip ahead.
        
        Args:
            sync_name: Unique identifier for sync operation
            last_updated_at: Last timestamp processed (for date-based syncs)
            last_cursor: Last cursor/offset processed (for cursor-based syncs)
        """
        try:
            checkpoint = self.db.query(SyncState).filter(SyncState.sync_name == sync_name).first()
            if checkpoint:
                if last_updated_at:
                    checkpoint.last_updated_at = last_updated_at
                if last_cursor:
                    checkpoint.last_cursor = last_cursor
                checkpoint.updated_at = datetime.now()
            else:
                checkpoint = SyncState(
                    sync_name=sync_name,
                    last_updated_at=last_updated_at,
                    last_cursor=last_cursor
                )
                self.db.add(checkpoint)
            self.db.commit()
            logger.debug(f"✅ Checkpoint saved: {sync_name} at {last_updated_at}")
        except Exception as e:
            logger.warning(f"⚠️  Failed to save checkpoint for {sync_name}: {e}")
            # Don't raise - checkpoint failure should not stop sync
            try:
                self.db.rollback()
            except:
                pass

    async def sync_events_batch_by_periods(
        self,
        start_date: datetime,
        end_date: datetime,
        period_days: int = 30,
        sync_name: str = "batch_period_sync",
        reset_checkpoint: bool = False,
        checkpoint_interval: int = 100,
        progress_callback: Optional[Callable[[Dict], None]] = None
    ) -> Dict[str, Any]:
        """
        Синхронизация событий пакетами по периодам (месяц/квартал)
        Это безопасный способ загрузить всю историю без упора в лимиты API
        
        Args:
            start_date: Начальная дата (самая ранняя)
            end_date: Конечная дата (текущая)
            period_days: Размер периода в днях (по умолчанию 30 = месяц)
            sync_name: Имя синхронизации для checkpoint
            reset_checkpoint: Сбросить checkpoint и начать заново
            checkpoint_interval: Интервал сохранения checkpoint
            progress_callback: Callback для прогресса
            
        Returns:
            Dict с результатами синхронизации
        """
        logger.info(f"📦 Starting batch sync by periods from {start_date.date()} to {end_date.date()}")
        logger.info(f"   Period size: {period_days} days")
        
        # Разбиваем период на части
        current_start = start_date
        total_results = {
            'total': 0,
            'new': 0,
            'updated': 0,
            'errors': 0,
            'periods_processed': 0,
            'periods': []
        }
        
        period_num = 0
        
        while current_start < end_date:
            period_num += 1
            # Вычисляем конец текущего периода
            current_end = min(current_start + timedelta(days=period_days), end_date)
            
            period_sync_name = f"{sync_name}_period_{period_num}"
            
            logger.info(f"\n{'='*80}")
            logger.info(f"📅 PERIOD {period_num}: {current_start.date()} → {current_end.date()}")
            logger.info(f"{'='*80}")
            
            try:
                # Синхронизируем текущий период
                period_result = await self.sync_events_for_period(
                    start_date=current_start,
                    end_date=current_end,
                    sync_name=period_sync_name,
                    reset_checkpoint=reset_checkpoint and period_num == 1,  # Reset only for first period
                    checkpoint_interval=checkpoint_interval,
                    progress_callback=progress_callback,
                    full_sync=False
                )
                
                # Суммируем результаты
                total_results['total'] += period_result.get('total', 0)
                total_results['new'] += period_result.get('new', 0)
                total_results['updated'] += period_result.get('updated', 0)
                total_results['errors'] += period_result.get('errors', 0)
                total_results['periods_processed'] += 1
                
                period_info = {
                    'period': period_num,
                    'start': current_start.isoformat(),
                    'end': current_end.isoformat(),
                    'result': period_result
                }
                total_results['periods'].append(period_info)
                
                logger.info(f"✅ Period {period_num} completed: {period_result.get('total', 0)} events")
                
            except Exception as e:
                logger.error(f"❌ Error in period {period_num}: {e}", exc_info=True)
                total_results['errors'] += 1
                # Продолжаем со следующим периодом даже при ошибке
                period_info = {
                    'period': period_num,
                    'start': current_start.isoformat(),
                    'end': current_end.isoformat(),
                    'error': str(e)
                }
                total_results['periods'].append(period_info)
            
            # Переходим к следующему периоду
            current_start = current_end
            
            # Небольшая пауза между периодами для снижения нагрузки
            if current_start < end_date:
                await asyncio.sleep(1)
        
        logger.info(f"\n{'='*80}")
        logger.info(f"✅ BATCH SYNC COMPLETED")
        logger.info(f"{'='*80}")
        logger.info(f"Total periods: {total_results['periods_processed']}")
        logger.info(f"Total events: {total_results['total']}")
        logger.info(f"New events: {total_results['new']}")
        logger.info(f"Errors: {total_results['errors']}")
        
        return total_results

    async def get_events_stats(self) -> Dict:
        """Get statistics about events"""
        try:
            total_events = self.db.query(func.count(AmoEvent.id)).scalar()
            
            last_event = self.db.query(AmoEvent).order_by(AmoEvent.date_created.desc()).first()
            
            events_by_type = self.db.query(
                AmoEvent.event_type,
                func.count(AmoEvent.id).label('count')
            ).group_by(AmoEvent.event_type).order_by(func.count(AmoEvent.id).desc()).limit(10).all()
            
            return {
                'total_events': total_events,
                'last_sync': last_event.date_created.isoformat() if last_event else None,
                'events_by_type': [
                    {'type': et[0] or 'unknown', 'count': et[1]}
                    for et in events_by_type
                ],
                'has_data': total_events > 0,
            }
        except Exception as e:
            logger.error(f"❌ Error getting events stats: {e}")
            return {
                'total_events': 0,
                'has_data': False,
                'error': str(e)
            }

