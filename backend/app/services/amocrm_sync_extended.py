"""
AmoCrmSyncExtended - Extended synchronization service
Synchronizes ALL available data from AmoCRM API v4:
- Leads (full data)
- Contacts
- Companies
- Users
- Pipelines & Statuses
- Custom Fields
- Notes/Events
- Tasks

Uses upsert logic to safely update existing data without losing anything.
"""
import asyncio
from typing import Dict, List, Optional, Any
from datetime import datetime
from loguru import logger
from sqlalchemy.orm import Session
from sqlalchemy import and_

from app.models.amo_contact import AmoContact
from app.models.amo_company import AmoCompany
from app.models.amo_pipeline import AmoPipeline
from app.models.amo_status import AmoStatus
from app.models.amo_custom_field import AmoCustomField
from app.models.amo_note import AmoNote
from app.models.amo_task import AmoTask
from app.models.user import User
from app.services.amo_service import AmoService


class AmoCrmSyncExtended:
    """
    Extended synchronization service for AmoCRM
    Safely synchronizes all available data with upsert logic
    """
    
    def __init__(self, db: Session, amo_service: AmoService):
        self.db = db
        self.amo_service = amo_service
        self.stats = {
            'contacts': {'new': 0, 'updated': 0, 'errors': 0},
            'companies': {'new': 0, 'updated': 0, 'errors': 0},
            'pipelines': {'new': 0, 'updated': 0, 'errors': 0},
            'statuses': {'new': 0, 'updated': 0, 'errors': 0},
            'custom_fields': {'new': 0, 'updated': 0, 'errors': 0},
            'notes': {'new': 0, 'updated': 0, 'errors': 0},
            'tasks': {'new': 0, 'updated': 0, 'errors': 0},
            'users': {'new': 0, 'updated': 0, 'errors': 0},
        }
    
    def _extract_phones(self, custom_fields: List[Dict]) -> tuple[Optional[str], Optional[str]]:
        """Extract primary phone and all phones from custom fields"""
        if not custom_fields:
            return None, None
        
        phones = []
        for field in custom_fields:
            if not isinstance(field, dict):
                continue
            field_code = field.get('field_code')
            if field_code == 'PHONE':
                values = field.get('values', [])
                for val in values:
                    if isinstance(val, dict):
                        phone = val.get('value')
                        if phone:
                            phones.append(str(phone))
        
        primary_phone = phones[0] if phones else None
        all_phones = ', '.join(phones) if len(phones) > 1 else primary_phone
        return primary_phone, all_phones
    
    def _extract_emails(self, custom_fields: List[Dict]) -> tuple[Optional[str], Optional[str]]:
        """Extract primary email and all emails from custom fields"""
        if not custom_fields:
            return None, None
        
        emails = []
        for field in custom_fields:
            if not isinstance(field, dict):
                continue
            field_code = field.get('field_code')
            if field_code == 'EMAIL':
                values = field.get('values', [])
                for val in values:
                    if isinstance(val, dict):
                        email = val.get('value')
                        if email:
                            emails.append(str(email))
        
        primary_email = emails[0] if emails else None
        all_emails = ', '.join(emails) if len(emails) > 1 else primary_email
        return primary_email, all_emails
    
    async def sync_contacts(self, limit: Optional[int] = None) -> Dict[str, int]:
        """
        Synchronize all contacts from AmoCRM
        Uses upsert logic: insert or update by external_id
        """
        logger.info("📥 Starting contacts synchronization...")
        
        page = 1
        max_pages = 1000  # Safety limit
        processed = 0
        
        while page <= max_pages:
            try:
                # Get contacts from AmoCRM API
                params = {
                    "limit": 250,  # AmoCRM max
                    "page": page,
                }
                
                response = await self.amo_service._make_request("GET", "contacts", params=params)
                
                if not response or not isinstance(response, dict):
                    logger.warning(f"⚠️  Invalid response for contacts page {page}")
                    break
                
                embedded = response.get('_embedded', {})
                contacts = embedded.get('contacts', [])
                
                if not contacts or not isinstance(contacts, list):
                    logger.info(f"✅ No more contacts (page {page})")
                    break
                
                logger.info(f"📦 Processing {len(contacts)} contacts (page {page})...")
                
                for contact_data in contacts:
                    try:
                        external_id = contact_data.get('id')
                        if not external_id:
                            logger.warning(f"⚠️  Contact without ID, skipping")
                            continue
                        
                        # Check if contact exists
                        existing = self.db.query(AmoContact).filter(
                            AmoContact.external_id == external_id
                        ).first()
                        
                        # Extract phones and emails
                        custom_fields = contact_data.get('custom_fields_values', [])
                        phone, all_phones = self._extract_phones(custom_fields)
                        email, all_emails = self._extract_emails(custom_fields)
                        
                        # Get responsible user info
                        responsible_user_id = contact_data.get('responsible_user_id')
                        responsible_user_name = None
                        if responsible_user_id:
                            # Try to get from cache or fetch
                            users_response = await self.amo_service.get_users()
                            if users_response and '_embedded' in users_response:
                                users = users_response['_embedded'].get('users', [])
                                for user in users:
                                    if user.get('id') == responsible_user_id:
                                        responsible_user_name = user.get('name')
                                        break
                        
                        # Get company info
                        company_id = None
                        company_name = None
                        if '_embedded' in contact_data:
                            companies = contact_data['_embedded'].get('companies', [])
                            if companies and len(companies) > 0:
                                company = companies[0]
                                company_id = company.get('id')
                                company_name = company.get('name')
                        
                        contact_dict = {
                            'external_id': external_id,
                            'name': contact_data.get('name'),
                            'first_name': contact_data.get('first_name'),
                            'last_name': contact_data.get('last_name'),
                            'phone': phone,
                            'email': email,
                            'all_phones': all_phones,
                            'all_emails': all_emails,
                            'responsible_user_id': responsible_user_id,
                            'responsible_user_name': responsible_user_name,
                            'company_id': company_id,
                            'company_name': company_name,
                            'created_at': contact_data.get('created_at'),
                            'updated_at': contact_data.get('updated_at'),
                            'created_by': contact_data.get('created_by'),
                            'updated_by': contact_data.get('updated_by'),
                            'custom_fields_values': custom_fields,
                            'raw_data': contact_data,
                        }
                        
                        if existing:
                            # Update existing
                            for key, value in contact_dict.items():
                                if hasattr(existing, key):
                                    setattr(existing, key, value)
                            self.stats['contacts']['updated'] += 1
                        else:
                            # Create new
                            new_contact = AmoContact(**contact_dict)
                            self.db.add(new_contact)
                            self.stats['contacts']['new'] += 1
                        
                        processed += 1
                        
                        # Commit every 50 records to avoid long transactions
                        if processed % 50 == 0:
                            self.db.commit()
                            logger.debug(f"✅ Committed {processed} contacts...")
                    
                    except Exception as e:
                        logger.error(f"❌ Error processing contact {contact_data.get('id')}: {e}")
                        self.stats['contacts']['errors'] += 1
                        self.db.rollback()
                        continue
                
                # Final commit for this page
                self.db.commit()
                
                # Check if last page
                if len(contacts) < 250:
                    break
                
                page += 1
                await asyncio.sleep(0.1)  # Rate limiting
            
            except Exception as e:
                logger.error(f"❌ Error fetching contacts page {page}: {e}")
                break
        
        logger.info(f"✅ Contacts sync completed: {self.stats['contacts']}")
        return self.stats['contacts']
    
    async def sync_companies(self, limit: Optional[int] = None) -> Dict[str, int]:
        """
        Synchronize all companies from AmoCRM
        Uses upsert logic: insert or update by external_id
        """
        logger.info("📥 Starting companies synchronization...")
        
        page = 1
        max_pages = 1000  # Safety limit
        processed = 0
        
        while page <= max_pages:
            try:
                # Get companies from AmoCRM API
                params = {
                    "limit": 250,  # AmoCRM max
                    "page": page,
                }
                
                response = await self.amo_service._make_request("GET", "companies", params=params)
                
                if not response or not isinstance(response, dict):
                    logger.warning(f"⚠️  Invalid response for companies page {page}")
                    break
                
                embedded = response.get('_embedded', {})
                companies = embedded.get('companies', [])
                
                if not companies or not isinstance(companies, list):
                    logger.info(f"✅ No more companies (page {page})")
                    break
                
                logger.info(f"📦 Processing {len(companies)} companies (page {page})...")
                
                for company_data in companies:
                    try:
                        external_id = company_data.get('id')
                        if not external_id:
                            logger.warning(f"⚠️  Company without ID, skipping")
                            continue
                        
                        # Check if company exists
                        existing = self.db.query(AmoCompany).filter(
                            AmoCompany.external_id == external_id
                        ).first()
                        
                        # Extract phones and emails
                        custom_fields = company_data.get('custom_fields_values', [])
                        phone, all_phones = self._extract_phones(custom_fields)
                        email, all_emails = self._extract_emails(custom_fields)
                        
                        # Get responsible user info
                        responsible_user_id = company_data.get('responsible_user_id')
                        responsible_user_name = None
                        if responsible_user_id:
                            users_response = await self.amo_service.get_users()
                            if users_response and '_embedded' in users_response:
                                users = users_response['_embedded'].get('users', [])
                                for user in users:
                                    if user.get('id') == responsible_user_id:
                                        responsible_user_name = user.get('name')
                                        break
                        
                        company_dict = {
                            'external_id': external_id,
                            'name': company_data.get('name'),
                            'phone': phone,
                            'email': email,
                            'all_phones': all_phones,
                            'all_emails': all_emails,
                            'responsible_user_id': responsible_user_id,
                            'responsible_user_name': responsible_user_name,
                            'created_at': company_data.get('created_at'),
                            'updated_at': company_data.get('updated_at'),
                            'created_by': company_data.get('created_by'),
                            'updated_by': company_data.get('updated_by'),
                            'custom_fields_values': custom_fields,
                            'raw_data': company_data,
                        }
                        
                        if existing:
                            # Update existing
                            for key, value in company_dict.items():
                                if hasattr(existing, key):
                                    setattr(existing, key, value)
                            self.stats['companies']['updated'] += 1
                        else:
                            # Create new
                            new_company = AmoCompany(**company_dict)
                            self.db.add(new_company)
                            self.stats['companies']['new'] += 1
                        
                        processed += 1
                        
                        # Commit every 50 records
                        if processed % 50 == 0:
                            self.db.commit()
                            logger.debug(f"✅ Committed {processed} companies...")
                    
                    except Exception as e:
                        logger.error(f"❌ Error processing company {company_data.get('id')}: {e}")
                        self.stats['companies']['errors'] += 1
                        self.db.rollback()
                        continue
                
                # Final commit for this page
                self.db.commit()
                
                # Check if last page
                if len(companies) < 250:
                    break
                
                page += 1
                await asyncio.sleep(0.1)  # Rate limiting
            
            except Exception as e:
                logger.error(f"❌ Error fetching companies page {page}: {e}")
                break
        
        logger.info(f"✅ Companies sync completed: {self.stats['companies']}")
        return self.stats['companies']
    
    async def sync_pipelines_and_statuses(self) -> Dict[str, Any]:
        """
        Synchronize pipelines and statuses from AmoCRM
        """
        logger.info("📥 Starting pipelines and statuses synchronization...")
        
        try:
            response = await self.amo_service.get_pipelines()
            
            if not response or not isinstance(response, dict):
                logger.warning("⚠️  Invalid response for pipelines")
                return {'pipelines': self.stats['pipelines'], 'statuses': self.stats['statuses']}
            
            embedded = response.get('_embedded', {})
            pipelines = embedded.get('pipelines', [])
            
            if not pipelines:
                logger.warning("⚠️  No pipelines found")
                return {'pipelines': self.stats['pipelines'], 'statuses': self.stats['statuses']}
            
            logger.info(f"📦 Processing {len(pipelines)} pipelines...")
            
            for pipeline_data in pipelines:
                try:
                    pipeline_id = pipeline_data.get('id')
                    if not pipeline_id:
                        continue
                    
                    # Upsert pipeline
                    existing_pipeline = self.db.query(AmoPipeline).filter(
                        AmoPipeline.external_id == pipeline_id
                    ).first()
                    
                    pipeline_dict = {
                        'external_id': pipeline_id,
                        'name': pipeline_data.get('name'),
                        'sort': pipeline_data.get('sort'),
                        'is_main': pipeline_data.get('is_main'),
                        'is_unsorted_on': pipeline_data.get('is_unsorted_on'),
                        'is_archive': pipeline_data.get('is_archive'),
                        'raw_data': pipeline_data,
                    }
                    
                    if existing_pipeline:
                        for key, value in pipeline_dict.items():
                            if hasattr(existing_pipeline, key):
                                setattr(existing_pipeline, key, value)
                        self.stats['pipelines']['updated'] += 1
                    else:
                        new_pipeline = AmoPipeline(**pipeline_dict)
                        self.db.add(new_pipeline)
                        self.stats['pipelines']['new'] += 1
                    
                    # Process statuses for this pipeline
                    embedded_statuses = pipeline_data.get('_embedded', {}).get('statuses', [])
                    if embedded_statuses:
                        for status_data in embedded_statuses:
                            try:
                                status_id = status_data.get('id')
                                if not status_id:
                                    continue
                                
                                # Upsert status
                                existing_status = self.db.query(AmoStatus).filter(
                                    AmoStatus.external_id == status_id
                                ).first()
                                
                                status_dict = {
                                    'external_id': status_id,
                                    'pipeline_id': pipeline_id,
                                    'pipeline_name': pipeline_data.get('name'),
                                    'name': status_data.get('name'),
                                    'sort': status_data.get('sort'),
                                    'is_editable': status_data.get('is_editable'),
                                    'color': status_data.get('color'),
                                    'type': status_data.get('type'),
                                    'raw_data': status_data,
                                }
                                
                                if existing_status:
                                    for key, value in status_dict.items():
                                        if hasattr(existing_status, key):
                                            setattr(existing_status, key, value)
                                    self.stats['statuses']['updated'] += 1
                                else:
                                    new_status = AmoStatus(**status_dict)
                                    self.db.add(new_status)
                                    self.stats['statuses']['new'] += 1
                            
                            except Exception as e:
                                logger.error(f"❌ Error processing status {status_data.get('id')}: {e}")
                                self.stats['statuses']['errors'] += 1
                                continue
                
                except Exception as e:
                    logger.error(f"❌ Error processing pipeline {pipeline_data.get('id')}: {e}")
                    self.stats['pipelines']['errors'] += 1
                    continue
            
            self.db.commit()
            logger.info(f"✅ Pipelines and statuses sync completed")
            logger.info(f"  Pipelines: {self.stats['pipelines']}")
            logger.info(f"  Statuses: {self.stats['statuses']}")
            
            return {'pipelines': self.stats['pipelines'], 'statuses': self.stats['statuses']}
        
        except Exception as e:
            logger.error(f"❌ Error in sync_pipelines_and_statuses: {e}")
            self.db.rollback()
            return {'pipelines': self.stats['pipelines'], 'statuses': self.stats['statuses']}
    
    async def sync_custom_fields(self, entity_types: List[str] = None) -> Dict[str, int]:
        """
        Synchronize custom fields for specified entity types
        entity_types: ['leads', 'contacts', 'companies', 'customers']
        """
        if entity_types is None:
            entity_types = ['leads', 'contacts', 'companies']
        
        logger.info(f"📥 Starting custom fields synchronization for: {entity_types}")
        
        for entity_type in entity_types:
            try:
                response = await self.amo_service.get_custom_fields(entity_type)
                
                if not response or not isinstance(response, dict):
                    logger.warning(f"⚠️  Invalid response for custom fields ({entity_type})")
                    continue
                
                custom_fields = response.get('_embedded', {}).get('custom_fields', [])
                
                if not custom_fields:
                    logger.info(f"✅ No custom fields for {entity_type}")
                    continue
                
                logger.info(f"📦 Processing {len(custom_fields)} custom fields for {entity_type}...")
                
                for field_data in custom_fields:
                    try:
                        field_id = field_data.get('id')
                        if not field_id:
                            continue
                        
                        # Upsert custom field
                        existing = self.db.query(AmoCustomField).filter(
                            and_(
                                AmoCustomField.external_id == field_id,
                                AmoCustomField.entity_type == entity_type
                            )
                        ).first()
                        
                        field_dict = {
                            'external_id': field_id,
                            'entity_type': entity_type,
                            'name': field_data.get('name'),
                            'code': field_data.get('code'),
                            'type': field_data.get('type'),
                            'sort': field_data.get('sort'),
                            'is_required': field_data.get('is_required'),
                            'is_deletable': field_data.get('is_deletable'),
                            'is_visible': field_data.get('is_visible'),
                            'is_api_only': field_data.get('is_api_only'),
                            'enums': field_data.get('enums'),
                            'raw_data': field_data,
                        }
                        
                        if existing:
                            for key, value in field_dict.items():
                                if hasattr(existing, key):
                                    setattr(existing, key, value)
                            self.stats['custom_fields']['updated'] += 1
                        else:
                            new_field = AmoCustomField(**field_dict)
                            self.db.add(new_field)
                            self.stats['custom_fields']['new'] += 1
                    
                    except Exception as e:
                        logger.error(f"❌ Error processing custom field {field_data.get('id')}: {e}")
                        self.stats['custom_fields']['errors'] += 1
                        continue
                
                self.db.commit()
            
            except Exception as e:
                logger.error(f"❌ Error fetching custom fields for {entity_type}: {e}")
                self.stats['custom_fields']['errors'] += 1
                continue
        
        logger.info(f"✅ Custom fields sync completed: {self.stats['custom_fields']}")
        return self.stats['custom_fields']
    
    async def sync_all(self) -> Dict[str, Any]:
        """
        Full synchronization of all available data from AmoCRM
        Safe for production - uses upsert logic, doesn't delete anything
        """
        logger.info("🚀 Starting full AmoCRM synchronization (EXTENDED)")
        logger.info("⚠️  This will sync: contacts, companies, pipelines, statuses, custom fields")
        
        try:
            # 1. Sync pipelines and statuses first (needed for reference)
            await self.sync_pipelines_and_statuses()
            
            # 2. Sync custom fields (needed for understanding data structure)
            await self.sync_custom_fields()
            
            # 3. Sync contacts
            await self.sync_contacts()
            
            # 4. Sync companies
            await self.sync_companies()
            
            logger.info("✅ Full extended sync completed!")
            logger.info(f"📊 Final stats: {self.stats}")
            
            return {
                'success': True,
                'stats': self.stats,
                'timestamp': datetime.now().isoformat(),
            }
        
        except Exception as e:
            logger.error(f"❌ Error in full sync: {e}", exc_info=True)
            self.db.rollback()
            return {
                'success': False,
                'error': str(e),
                'stats': self.stats,
                'timestamp': datetime.now().isoformat(),
            }

