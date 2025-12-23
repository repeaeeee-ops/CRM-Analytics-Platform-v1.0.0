"""
Extended AmoCRM synchronization endpoints
Provides endpoints for full synchronization of all AmoCRM data
"""
from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.orm import Session
from typing import Dict, Any
from loguru import logger

from app.database import get_db
from app.services.amo_service import AmoService
from app.services.amo_auth_service import AmoAuthService
from app.services.amocrm_sync_extended import AmoCrmSyncExtended

router = APIRouter(prefix="/amocrm-sync-extended", tags=["amocrm-sync-extended"])


def get_amo_service() -> AmoService:
    """Dependency to get AmoService instance"""
    auth_service = AmoAuthService()
    return AmoService(auth_service)


@router.post("/sync-all", response_model=Dict[str, Any])
async def sync_all_extended(
    db: Session = Depends(get_db),
    amo_service: AmoService = Depends(get_amo_service)
):
    """
    Full extended synchronization of all AmoCRM data
    
    Synchronizes:
    - Contacts
    - Companies
    - Pipelines & Statuses
    - Custom Fields
    
    Uses upsert logic - safe for production, doesn't delete existing data.
    """
    try:
        sync_service = AmoCrmSyncExtended(db, amo_service)
        result = await sync_service.sync_all()
        
        if result.get('success'):
            return {
                "status": "success",
                "message": "Extended synchronization completed successfully",
                **result
            }
        else:
            raise HTTPException(
                status_code=500,
                detail=f"Synchronization failed: {result.get('error')}"
            )
    
    except Exception as e:
        logger.error(f"❌ Error in extended sync endpoint: {e}", exc_info=True)
        raise HTTPException(status_code=500, detail=str(e))


@router.post("/sync-contacts", response_model=Dict[str, Any])
async def sync_contacts(
    db: Session = Depends(get_db),
    amo_service: AmoService = Depends(get_amo_service)
):
    """
    Synchronize contacts from AmoCRM
    """
    try:
        sync_service = AmoCrmSyncExtended(db, amo_service)
        stats = await sync_service.sync_contacts()
        
        return {
            "status": "success",
            "message": "Contacts synchronization completed",
            "stats": stats
        }
    
    except Exception as e:
        logger.error(f"❌ Error in contacts sync: {e}", exc_info=True)
        raise HTTPException(status_code=500, detail=str(e))


@router.post("/sync-companies", response_model=Dict[str, Any])
async def sync_companies(
    db: Session = Depends(get_db),
    amo_service: AmoService = Depends(get_amo_service)
):
    """
    Synchronize companies from AmoCRM
    """
    try:
        sync_service = AmoCrmSyncExtended(db, amo_service)
        stats = await sync_service.sync_companies()
        
        return {
            "status": "success",
            "message": "Companies synchronization completed",
            "stats": stats
        }
    
    except Exception as e:
        logger.error(f"❌ Error in companies sync: {e}", exc_info=True)
        raise HTTPException(status_code=500, detail=str(e))


@router.post("/sync-pipelines-statuses", response_model=Dict[str, Any])
async def sync_pipelines_statuses(
    db: Session = Depends(get_db),
    amo_service: AmoService = Depends(get_amo_service)
):
    """
    Synchronize pipelines and statuses from AmoCRM
    """
    try:
        sync_service = AmoCrmSyncExtended(db, amo_service)
        result = await sync_service.sync_pipelines_and_statuses()
        
        return {
            "status": "success",
            "message": "Pipelines and statuses synchronization completed",
            **result
        }
    
    except Exception as e:
        logger.error(f"❌ Error in pipelines/statuses sync: {e}", exc_info=True)
        raise HTTPException(status_code=500, detail=str(e))


@router.post("/sync-custom-fields", response_model=Dict[str, Any])
async def sync_custom_fields(
    entity_types: list[str] = None,
    db: Session = Depends(get_db),
    amo_service: AmoService = Depends(get_amo_service)
):
    """
    Synchronize custom fields from AmoCRM
    
    entity_types: List of entity types to sync (default: ['leads', 'contacts', 'companies'])
    """
    try:
        if entity_types is None:
            entity_types = ['leads', 'contacts', 'companies']
        
        sync_service = AmoCrmSyncExtended(db, amo_service)
        stats = await sync_service.sync_custom_fields(entity_types)
        
        return {
            "status": "success",
            "message": "Custom fields synchronization completed",
            "stats": stats
        }
    
    except Exception as e:
        logger.error(f"❌ Error in custom fields sync: {e}", exc_info=True)
        raise HTTPException(status_code=500, detail=str(e))

