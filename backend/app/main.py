"""
Main FastAPI application
CRM Analytics Platform - Python Backend
Converted from TypeScript NestJS
"""
import os
from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from loguru import logger
from dotenv import load_dotenv

from app.database import init_db
from app.routers.health import router as health_router
from app.routers.amo_events import router as amo_events_router
from app.routers.analytics import router as analytics_router
from app.routers.zoom_meetings import router as zoom_meetings_router
from app.routers.zoom_by_cc import router as zoom_by_cc_router
from app.routers.agents import router as agents_router
from app.routers.amocrm_sync_extended import router as amocrm_sync_extended_router

# Load environment variables
load_dotenv()

# Create FastAPI app
app = FastAPI(
    title="CRM Analytics Platform",
    description="Full-featured CRM Analytics Platform with AmoCRM integration",
    version="1.0.0",
    docs_url="/api/docs",
    redoc_url="/api/redoc"
)

# Configure CORS
origins = os.getenv("CORS_ORIGINS", "http://localhost:3001,http://localhost:3000").split(",")

app.add_middleware(
    CORSMiddleware,
    allow_origins=origins,
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# Include routers
app.include_router(health_router)
app.include_router(amo_events_router)
app.include_router(analytics_router)
app.include_router(zoom_meetings_router)
app.include_router(zoom_by_cc_router)
app.include_router(agents_router)
app.include_router(amocrm_sync_extended_router)


@app.on_event("startup")
async def startup_event():
    """Initialize application on startup"""
    logger.info("🚀 Starting CRM Analytics Platform...")
    
    # Initialize database tables
    try:
        init_db()
        logger.info("✅ Database initialized successfully")
    except Exception as e:
        logger.warning(f"⚠️ Database initialization warning: {e}")
        logger.info("🔄 Application will continue - database may need manual setup")
    
    logger.info(f"🎯 Server running on port {os.getenv('PORT', 3000)}")
    logger.info(f"📊 API Documentation: http://localhost:{os.getenv('PORT', 3000)}/api/docs")


@app.on_event("shutdown")
async def shutdown_event():
    """Cleanup on shutdown"""
    logger.info("👋 Shutting down CRM Analytics Platform...")


@app.get("/")
async def root():
    """Root endpoint"""
    return {
        "message": "CRM Analytics Platform API",
        "version": "1.0.0",
        "status": "running",
        "docs": "/api/docs"
    }


@app.get("/api")
async def api_info():
    """API information"""
    return {
        "name": "CRM Analytics Platform API",
        "version": "1.0.0",
        "endpoints": {
            "health": "/health",
            "amo_events": "/amo-events",
            "analytics": "/analytics",
            "zoom_meetings": "/zoom-meetings",
            "zoom_by_cc": "/zoom-by-cc",
            "agents": "/agents"
        },
        "documentation": "/api/docs"
    }


if __name__ == "__main__":
    import uvicorn
    
    port = int(os.getenv("PORT", 8000))  # Port 8000 to avoid conflict with frontend on 3000
    host = os.getenv("HOST", "0.0.0.0")
    debug = os.getenv("DEBUG", "True").lower() == "true"
    
    uvicorn.run(
        "app.main:app",
        host=host,
        port=port,
        reload=debug,
        log_level="info"
    )

