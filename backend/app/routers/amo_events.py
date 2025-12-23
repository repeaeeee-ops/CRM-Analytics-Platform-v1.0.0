"""
AmoCRM Events API endpoints
Converted from TypeScript NestJS controller
"""
from datetime import datetime, timedelta
from typing import Optional, Dict
from fastapi import APIRouter, Depends, Query, BackgroundTasks
from fastapi.responses import JSONResponse
from sqlalchemy.orm import Session
from loguru import logger
import asyncio
import uuid

from app.database import get_db
from app.services.amo_auth_service import AmoAuthService
from app.services.amo_service import AmoService
from app.services.amo_events_service import AmoEventsService
from app.services.data_normalizer import DataNormalizer
from app.services.sync_utils import RateLimiter

router = APIRouter(prefix="/amo-events", tags=["amo-events"])

# Global rate limiter shared across all requests (50 rps for AmoCRM)
_global_rate_limiter = RateLimiter(rps=50.0)

# Simple in-memory job tracking (for observability)
_sync_jobs: Dict[str, Dict] = {}


def get_amo_events_service(db: Session = Depends(get_db)) -> AmoEventsService:
    """Dependency to get AmoEventsService instance"""
    auth_service = AmoAuthService()
    # Use shared rate limiter for consistent rate limiting
    amo_service = AmoService(auth_service, rate_limiter=_global_rate_limiter)
    return AmoEventsService(db, amo_service, batch_size=1000)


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
                # КРИТИЧЕСКАЯ ЗАЩИТА: Гарантируем, что lead_status_active всегда bool
                for key, value in event_dto.items():
                    if hasattr(event, key) and key != 'raw' and key != 'event_id':
                        # Защита для lead_status_active
                        if key == "lead_status_active" and not isinstance(value, bool) and value is not None:
                            if isinstance(value, (int, float)) and value in (0, 1):
                                value = bool(value)
                            elif isinstance(value, str):
                                value = value.lower() in ("true", "1", "yes")
                            else:
                                logger.warning(f"⚠️  Invalid lead_status_active value in update-all: {value}, setting to False")
                                value = False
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


@router.post("/sync")
async def sync_events(
    start_date: str = Query(..., description="Start date in YYYY-MM-DD format"),
    end_date: str = Query(..., description="End date in YYYY-MM-DD format"),
    reset: bool = Query(False, description="Reset checkpoint and start from beginning"),
    service: AmoEventsService = Depends(get_amo_events_service)
):
    """
    Synchronize events from AmoCRM for specified date range
    
    Example:
    POST /amo-events/sync?start_date=2025-06-01&end_date=2025-12-15
    
    This endpoint:
    - Loads all leads from AmoCRM for the period
    - Transforms them to events with 92 fields
    - Enriches raw_json with full AmoCRM data (contacts, companies, notes, tasks)
    - Uses upsert logic to avoid duplicates
    - Safe for production - doesn't delete existing data
    """
    from loguru import logger
    
    try:
        # Parse dates
        start = datetime.fromisoformat(start_date)
        end = datetime.fromisoformat(end_date)
        
        # Validate dates
        if start > end:
            return {
                "success": False,
                "error": "start_date must be before end_date"
            }
        
        # Generate job ID for observability
        job_id = str(uuid.uuid4())
        sync_name = f"amo_events_{start_date}_{end_date}"
        
        logger.info(f"🔄 Starting sync from {start_date} to {end_date} (job_id={job_id})")
        
        # Initialize job tracking
        _sync_jobs[job_id] = {
            "job_id": job_id,
            "sync_name": sync_name,
            "start_date": start_date,
            "end_date": end_date,
            "status": "running",
            "started_at": datetime.now().isoformat(),
            "progress": {
                "leads_processed": 0,
                "events_processed": 0,
                "errors": 0
            }
        }
        
        # Define sync function with progress tracking
        async def run_sync():
                try:
                    # Update job status
                    _sync_jobs[job_id]["status"] = "loading_references"
                    _sync_jobs[job_id]["updated_at"] = datetime.now().isoformat()
                    
                    # Load reference data first (users, pipelines, statuses)
                    logger.info(f"📚 [{job_id}] Loading reference dictionaries...")
                    await service.load_reference_dictionaries()
                    logger.info(f"✅ [{job_id}] Reference dictionaries loaded")
                    
                    # Update job status
                    _sync_jobs[job_id]["status"] = "syncing"
                    _sync_jobs[job_id]["updated_at"] = datetime.now().isoformat()
                    
                    # Start synchronization with checkpoint support and progress callback
                    logger.info(f"📥 [{job_id}] Starting data synchronization (reset={reset}, period={start_date} to {end_date})...")
                    
                    # Progress callback to update job status
                    def update_progress(progress_data: dict):
                        if job_id in _sync_jobs:
                            _sync_jobs[job_id]["progress"].update({
                                "leads_processed": progress_data.get("processed_leads", 0),
                                "events_processed": progress_data.get("new_events", 0),
                                "events_saved": progress_data.get("saved_events", 0),
                                "errors": progress_data.get("errors", 0)
                            })
                            _sync_jobs[job_id]["updated_at"] = datetime.now().isoformat()
                            if "last_checkpoint" in progress_data:
                                _sync_jobs[job_id]["last_checkpoint"] = progress_data["last_checkpoint"]
                    
                    result = await service.sync_events_for_period(
                        start, 
                        end,
                        sync_name=sync_name,
                        reset_checkpoint=reset,
                        checkpoint_interval=100,
                        progress_callback=update_progress
                    )
                    
                    # Validate result - check if we actually saved data
                    total_events = result.get('total', 0)
                    if total_events == 0:
                        logger.warning(f"⚠️  [{job_id}] Sync completed but no events were saved! This might indicate an issue.")
                        _sync_jobs[job_id]["last_error"] = "No events saved - possible issue with date range, filters, or checkpoint"
                    
                    # Update job status
                    _sync_jobs[job_id]["status"] = "completed"
                    _sync_jobs[job_id]["completed_at"] = datetime.now().isoformat()
                    _sync_jobs[job_id]["updated_at"] = datetime.now().isoformat()
                    _sync_jobs[job_id]["result"] = result
                    
                    logger.info(f"✅ [{job_id}] Sync completed: {total_events} events processed, {result.get('errors', 0)} errors")
                    return result
                except Exception as e:
                    # Update job status
                    _sync_jobs[job_id]["status"] = "failed"
                    _sync_jobs[job_id]["failed_at"] = datetime.now().isoformat()
                    _sync_jobs[job_id]["updated_at"] = datetime.now().isoformat()
                    _sync_jobs[job_id]["last_error"] = str(e)
                    
                    logger.error(f"❌ [{job_id}] Sync failed: {e}", exc_info=True)
                    raise
        
        # Run in background by default (non-blocking)
        task = asyncio.create_task(run_sync())
        
        # Add exception logging callback for observability
        def log_task_exception(task):
            try:
                task.result()  # This will raise exception if task failed
            except Exception as e:
                logger.error(f"❌ [{job_id}] Background sync task failed: {e}", exc_info=True)
                _sync_jobs[job_id]["status"] = "failed"
                _sync_jobs[job_id]["failed_at"] = datetime.now().isoformat()
                _sync_jobs[job_id]["error"] = str(e)
        
        task.add_done_callback(log_task_exception)
        
        return {
            "success": True,
            "message": f"Synchronization started in background for period {start_date} to {end_date}",
            "job_id": job_id,
            "period": {
                "start": start.isoformat(),
                "end": end.isoformat(),
                "days": (end - start).days
            },
            "status": "started",
            "note": f"Check logs for progress. Use /amo-events/sync/status?job_id={job_id} to see status.",
            "timestamp": datetime.now().isoformat()
        }
    
    except ValueError as e:
        logger.error(f"❌ Invalid date format: {e}")
        return {
            "success": False,
            "error": f"Invalid date format. Use YYYY-MM-DD format. Error: {str(e)}"
        }
    except Exception as e:
        logger.error(f"❌ Error in sync: {e}", exc_info=True)
        return {
            "success": False,
            "error": str(e)
        }


@router.get("/sync/status")
async def get_sync_status(
    job_id: str = Query(..., description="Job ID from sync start response"),
    service: AmoEventsService = Depends(get_amo_events_service)
):
    """
    Get status of a sync job
    
    Example:
    GET /amo-events/sync/status?job_id=123e4567-e89b-12d3-a456-426614174000
    """
    if job_id not in _sync_jobs:
        return {
            "success": False,
            "error": f"Job {job_id} not found. It may have completed and been cleaned up, or never existed."
        }
    
    job = _sync_jobs[job_id]
    
    # Try to get current stats from database
    try:
        stats = await service.get_events_stats()
        job["current_stats"] = stats
    except:
        pass
    
    return {
        "success": True,
        "job": job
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

