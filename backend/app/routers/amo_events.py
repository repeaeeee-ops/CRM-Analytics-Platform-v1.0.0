"""
AmoCRM Events API endpoints
Converted from TypeScript NestJS controller
"""
from datetime import datetime, timedelta
from typing import Optional
from fastapi import APIRouter, Depends, Query
from fastapi.responses import JSONResponse
from sqlalchemy.orm import Session
from loguru import logger

from app.database import get_db
from app.services.amo_auth_service import AmoAuthService
from app.services.amo_service import AmoService
from app.services.amo_events_service import AmoEventsService
from app.services.data_normalizer import DataNormalizer

router = APIRouter(prefix="/amo-events", tags=["amo-events"])


def get_amo_events_service(db: Session = Depends(get_db)) -> AmoEventsService:
    """Dependency to get AmoEventsService instance"""
    auth_service = AmoAuthService()
    amo_service = AmoService(auth_service)
    return AmoEventsService(db, amo_service)


@router.post("/update-all")
async def update_all_events(service: AmoEventsService = Depends(get_amo_events_service)):
    """Force update all existing events with fresh reference data (names, pipelines, statuses)"""
    from app.models.amo_event import AmoEvent
    from app.services.amo_service import AmoService
    from app.services.amo_auth_service import AmoAuthService
    
    try:
        # Load reference dictionaries first
        await service.load_reference_dictionaries()
        
        # Get all events
        all_events = service.db.query(AmoEvent).all()
        
        updated_count = 0
        errors = []
        
        for event in all_events:
            try:
                # Get fresh lead data
                lead_data = await service.amo_service.get_lead_details(event.lead_id)
                
                if not lead_data:
                    continue
                
                # Create event dict for transformation
                # Use the MOST RECENT timestamp from lead_data to match AmoCRM exactly
                # AmoCRM shows the latest update time, so we use updated_at or created_at from fresh lead data
                event_timestamp = lead_data.get('updated_at') or lead_data.get('created_at') or event.event_created_at
                event_dict = {
                    'id': event.id,
                    'created_at': event_timestamp,  # Use fresh timestamp from AmoCRM
                    'note_type': event.event_type or 'lead_updated',
                    'created_by': event.event_created_by_id,
                }
                
                # Transform with fresh reference data
                event_dto = await service.transform_amo_data_to_event(lead_data, event_dict)
                
                # Update the event - update ALL fields including None
                for key, value in event_dto.items():
                    if hasattr(event, key) and key != 'raw' and key != 'event_id':
                        setattr(event, key, value)
                
                updated_count += 1
                
                if updated_count % 50 == 0:
                    service.db.commit()
                    
            except Exception as e:
                errors.append(f"Event {event.id}: {str(e)}")
                continue
        
        service.db.commit()
        
        return {
            "success": True,
            "message": f"Updated {updated_count} events",
            "total": len(all_events),
            "updated": updated_count,
            "errors": errors[:10] if errors else []
        }
        
    except Exception as e:
        service.db.rollback()
        return {
            "success": False,
            "error": str(e)
        }


@router.get("/health")
async def health():
    """Health check for amo-events service"""
    return {
        "status": "healthy",
        "service": "amo-events",
        "timestamp": datetime.now().isoformat()
    }


@router.post("/sync/quick")
async def quick_sync(service: AmoEventsService = Depends(get_amo_events_service)):
    """Quick sync - last 24 hours"""
    end_date = datetime.now()
    start_date = end_date - timedelta(days=1)
    
    # Load reference data first
    await service.load_reference_dictionaries()
    
    result = await service.sync_events_for_period(start_date, end_date)
    
    return {
        "success": True,
        "message": "Quick sync completed",
        "period": {
            "start": start_date.isoformat(),
            "end": end_date.isoformat(),
            "days": 1
        },
        "results": result,
        "timestamp": datetime.now().isoformat()
    }


@router.post("/sync/manual")
async def manual_sync(
    days: int = Query(default=7, ge=1, le=365),
    service: AmoEventsService = Depends(get_amo_events_service)
):
    """Manual sync for specified days with detailed logging"""
    from loguru import logger
    
    end_date = datetime.now()
    start_date = end_date - timedelta(days=days)
    
    logger.info(f"🔄 Starting manual sync for last {days} days ({start_date.date()} to {end_date.date()})")
    
    # Load reference data first
    logger.info("📚 Loading reference dictionaries...")
    await service.load_reference_dictionaries()
    logger.info("✅ Reference dictionaries loaded")
    
    logger.info("📥 Starting data synchronization...")
    result = await service.sync_events_for_period(start_date, end_date)
    
    logger.info(f"✅ Sync completed: {result.get('total', 0)} events processed")
    
    return {
        "success": True,
        "message": f"Manual sync completed for last {days} days",
        "period": {
            "start": start_date.isoformat(),
            "end": end_date.isoformat(),
            "days": days
        },
        "results": result,
        "timestamp": datetime.now().isoformat()
    }


@router.post("/sync/bulk")
async def bulk_sync(
    months: int = Query(default=1, ge=1, le=24),
    limit: Optional[int] = Query(default=None),
    service: AmoEventsService = Depends(get_amo_events_service)
):
    """
    Bulk synchronization for large date ranges
    Similar to TypeScript version
    """
    end_date = datetime.now()
    start_date = end_date - timedelta(days=months * 30)
    
    # Load reference data first
    await service.load_reference_dictionaries()
    
    result = await service.sync_events_for_period(start_date, end_date)
    
    return {
        "success": True,
        "message": f"Bulk sync completed for {months} months",
        "period": {
            "start": start_date.isoformat(),
            "end": end_date.isoformat(),
            "months": months
        },
        "results": result,
        "timestamp": datetime.now().isoformat()
    }


@router.get("/live")
async def get_events_live(
    service: AmoEventsService = Depends(get_amo_events_service)
):
    """
    Get the last 1200 most recent deals DIRECTLY from AmoCRM API (live data).
    This endpoint is used ONLY for the main dashboard table.
    Returns data in the same format as the regular /amo-events endpoint (92 fields).
    
    IMPORTANT: This does NOT use the database - it fetches fresh data from AmoCRM.
    Other parts of the system continue to use the regular /amo-events endpoint.
    """
    from loguru import logger
    import asyncio
    
    try:
        logger.info("🔄 Fetching last 1200 leads directly from AmoCRM...")
        
        # Add timeout for the entire operation (25 seconds)
        try:
            # Load reference dictionaries (users, groups, pipelines, statuses)
            # This is required for proper data transformation
            await asyncio.wait_for(
                service.load_reference_dictionaries(),
                timeout=10.0  # 10 seconds timeout for loading dictionaries
            )
        except asyncio.TimeoutError:
            logger.error("❌ Timeout loading reference dictionaries")
            return {
                "events": [],
                "total": 0,
                "limit": 1200,
                "offset": 0,
                "has_more": False,
                "source": "amo_live",
                "error": "Timeout loading reference data from AmoCRM"
            }
        
        # Get last 200 leads from AmoCRM API with timeout
        try:
            leads = await asyncio.wait_for(
                service.amo_service.get_last_1200_leads(),
                timeout=15.0  # 15 seconds timeout for fetching leads
            )
        except asyncio.TimeoutError:
            logger.error("❌ Timeout fetching leads from AmoCRM")
            return {
                "events": [],
                "total": 0,
                "limit": 1200,
                "offset": 0,
                "has_more": False,
                "source": "amo_live",
                "error": "Timeout fetching leads from AmoCRM API"
            }
        
        if not leads:
            logger.warning("⚠️  No leads returned from AmoCRM API")
            return {
                "events": [],
                "total": 0,
                "limit": 1200,
                "offset": 0,
                "has_more": False,
                "source": "amo_live"
            }
        
        logger.info(f"✅ Fetched {len(leads)} leads from AmoCRM, transforming to events...")
        
        # Transform each lead to event format (92 fields)
        events = []
        for lead in leads:
            try:
                # Create minimal event dict for transformation
                # We use lead.updated_at as the event timestamp to match AmoCRM display
                event_dict = {
                    'id': None,  # No specific event ID for live leads
                    'created_at': lead.get('updated_at') or lead.get('created_at'),
                    'note_type': 'lead_updated',  # Default event type
                    'created_by': lead.get('responsible_user_id'),
                }
                
                # Transform lead data to event DTO (92 fields)
                event_dto = await service.transform_amo_data_to_event(lead, event_dict)
                
                # Convert datetime objects to ISO strings for JSON serialization
                # This matches the format from to_dict() method
                if 'date_created' in event_dto and hasattr(event_dto['date_created'], 'isoformat'):
                    iso_str = event_dto['date_created'].isoformat()
                    if not iso_str.endswith('Z') and '+' not in iso_str and iso_str.count('-') < 3:
                        iso_str = iso_str + 'Z'
                    event_dto['date_created'] = iso_str
                
                events.append(event_dto)
                
            except Exception as e:
                logger.error(f"❌ Error transforming lead {lead.get('id')}: {e}")
                continue
        
        logger.info(f"✅ Successfully transformed {len(events)} events")
        
        # Sort by lead_updated_at DESC (most recent first) to match AmoCRM order
        events.sort(
            key=lambda e: e.get('lead_updated_at') or e.get('event_created_at') or 0,
            reverse=True
        )
        
        # Limit to exactly 1200 (in case we got more)
        events = events[:1200]
        
        # Нормализуем данные для frontend (гарантируем правильный маппинг полей)
        normalized_events = DataNormalizer.normalize_events_list(events)
        
        # Проверяем порядок ключей в первой строке для отладки
        if normalized_events and len(normalized_events) > 0:
            first_row_keys = list(normalized_events[0].keys())
            # Находим позиции критически важных полей
            try:
                lead_source_idx = first_row_keys.index('lead_source')
                group_idx = first_row_keys.index('lead_responsible_user_group')
                contacts_id_idx = first_row_keys.index('contacts_id')
                contacts_phones_idx = first_row_keys.index('contacts_phones')
                logger.info(f"🔍 JSON key order check (live): lead_source={lead_source_idx}, group={group_idx}, contacts_id={contacts_id_idx}, contacts_phones={contacts_phones_idx}")
                logger.info(f"🔍 First 10 keys in JSON (live): {first_row_keys[:10]}")
            except ValueError as e:
                logger.warning(f"⚠️  Key not found in normalized data (live): {e}")
        
        # Создаем ответ с заголовками для отключения кэширования
        response_data = {
            "events": normalized_events,
            "total": len(normalized_events),
            "limit": 200,
            "offset": 0,
            "has_more": False,
            "source": "amo_live"
        }
        
        # Возвращаем JSONResponse с заголовками для предотвращения кэширования
        # FastAPI сохраняет порядок OrderedDict при сериализации JSON (Python 3.7+)
        # Это критически важно для правильного отображения колонок на фронтенде
        response = JSONResponse(content=response_data)
        response.headers["Cache-Control"] = "no-store, no-cache, must-revalidate, max-age=0"
        response.headers["Pragma"] = "no-cache"
        response.headers["Expires"] = "0"
        
        return response
        
    except Exception as e:
        logger.error(f"❌ Error in get_events_live: {e}")
        import traceback
        logger.error(traceback.format_exc())
        return {
            "events": [],
            "total": 0,
            "limit": 200,
            "offset": 0,
            "has_more": False,
            "source": "amo_live",
            "error": str(e)
        }


@router.get("")
async def get_events(
    start_date: Optional[str] = Query(default=None),
    end_date: Optional[str] = Query(default=None),
    event_type: Optional[str] = Query(default=None),
    limit: int = Query(default=1200, le=1200),  # Default 1200, max 1200 for performance
    offset: int = Query(default=0),
    lead_id: Optional[int] = Query(default=None),
    db: Session = Depends(get_db)
):
    """
    Get events from DATABASE - ALWAYS returns the LAST 1200 most recent deals by date.
    Sorted by lead_updated_at (most recent update) DESC, then event_created_at, then date_created.
    Filters are applied, but result is always limited to 1200 most recent deals.
    
    IMPORTANT: This endpoint uses the DATABASE as the source.
    For live data from AmoCRM, use /amo-events/live instead.
    """
    from app.models.amo_event import AmoEvent
    from sqlalchemy import and_, desc, nullslast
    
    query = db.query(AmoEvent)
    
    # Apply filters first (if any)
    filters = []
    
    if start_date:
        filters.append(AmoEvent.date_created >= datetime.fromisoformat(start_date))
    if end_date:
        filters.append(AmoEvent.date_created <= datetime.fromisoformat(end_date))
    if event_type:
        filters.append(AmoEvent.event_type == event_type)
    if lead_id:
        filters.append(AmoEvent.lead_id == lead_id)
    
    if filters:
        query = query.filter(and_(*filters))
    
    # ALWAYS sort by date (most recent first) to get the LAST 200 deals
    # Priority: lead_updated_at > event_created_at > date_created
    # lead_updated_at is the most accurate field for "most recent deal activity"
    query = query.order_by(
        nullslast(desc(AmoEvent.lead_updated_at)),  # Most recent update time (preferred)
        nullslast(desc(AmoEvent.event_created_at)),  # Event creation time (fallback)
        desc(AmoEvent.date_created)                  # Database record creation (last resort)
    )
    
    # Get total count before limiting
    total = query.count()
    
    # ALWAYS limit to 1200 most recent deals (after sorting)
    # This ensures we get exactly the LAST 1200 deals by date
    events = query.limit(1200).offset(offset).all()
    
    # Нормализуем данные для frontend (гарантируем правильный маппинг полей)
    raw_events = [event.to_dict() for event in events]
    normalized_events = DataNormalizer.normalize_events_list(raw_events)
    
    # Проверяем порядок ключей в первой строке для отладки
    if normalized_events and len(normalized_events) > 0:
        first_row_keys = list(normalized_events[0].keys())
        # Находим позиции критически важных полей
        try:
            lead_source_idx = first_row_keys.index('lead_source')
            group_idx = first_row_keys.index('lead_responsible_user_group')
            contacts_id_idx = first_row_keys.index('contacts_id')
            contacts_phones_idx = first_row_keys.index('contacts_phones')
            logger.info(f"🔍 JSON key order check: lead_source={lead_source_idx}, group={group_idx}, contacts_id={contacts_id_idx}, contacts_phones={contacts_phones_idx}")
            logger.info(f"🔍 First 10 keys in JSON: {first_row_keys[:10]}")
        except ValueError as e:
            logger.warning(f"⚠️  Key not found in normalized data: {e}")
    
    # Создаем ответ с заголовками для отключения кэширования
    response_data = {
        "events": normalized_events,
        "total": total,
        "limit": limit,
        "offset": offset,
        "has_more": (offset + limit) < total,
        "source": "database"
    }
    
    # Возвращаем JSONResponse с заголовками для предотвращения кэширования
    # FastAPI сохраняет порядок OrderedDict при сериализации JSON (Python 3.7+)
    # Это критически важно для правильного отображения колонок на фронтенде
    response = JSONResponse(content=response_data)
    response.headers["Cache-Control"] = "no-store, no-cache, must-revalidate, max-age=0"
    response.headers["Pragma"] = "no-cache"
    response.headers["Expires"] = "0"
    
    return response

