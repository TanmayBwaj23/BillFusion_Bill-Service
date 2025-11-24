"""
BillFusion Billing Service - Main Application
FastAPI application for billing model management and calculations
"""
from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from contextlib import asynccontextmanager
import logging

from app.core.config import settings
from app.core.database import init_db, close_db
# Import models to ensure they are registered with Base.metadata
from app.models import billing_models, client_models

# Configure logging
logging.basicConfig(
    level=getattr(logging, settings.LOG_LEVEL),
    format='%(asctime)s - %(name)s - %(levelname)s - %(message)s'
)
logger = logging.getLogger(__name__)


@asynccontextmanager
async def lifespan(app: FastAPI):
    """
    Handle startup and shutdown events
    """
    # Startup
    logger.info(f"Starting {settings.APP_NAME} v{settings.APP_VERSION}")
    logger.info(f"Environment: {settings.ENVIRONMENT}")
    
    # Initialize database
    await init_db()
    logger.info("Database initialized")
    
    yield
    
    # Shutdown
    logger.info("Shutting down...")
    await close_db()
    logger.info("Database connections closed")


# Create FastAPI application
app = FastAPI(
    title=settings.APP_NAME,
    version=settings.APP_VERSION,
    description="Comprehensive billing model service supporting Package, Trip, and Hybrid models",
    docs_url="/docs" if settings.DEBUG else None,
    redoc_url="/redoc" if settings.DEBUG else None,
    lifespan=lifespan
)

from fastapi.staticfiles import StaticFiles
import os

# Configure CORS
app.add_middleware(
    CORSMiddleware,
    allow_origins=settings.CORS_ORIGINS,
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# Mount static files
static_dir = os.path.join(os.path.dirname(__file__), "static")
if not os.path.exists(static_dir):
    os.makedirs(static_dir)
app.mount("/static", StaticFiles(directory=static_dir), name="static")


# ========== Health Check ==========

@app.get("/")
async def root():
    """Root endpoint"""
    return {
        "service": settings.APP_NAME,
        "version": settings.APP_VERSION,
        "status": "running",
        "environment": settings.ENVIRONMENT
    }


@app.get("/health")
async def health_check():
    """Health check endpoint"""
    return {
        "status": "healthy",
        "service": settings.APP_NAME,
        "version": settings.APP_VERSION
    }


# ========== API Routers ==========
from app.api.v1 import package, trip, hybrid, billing, payout, dashboard, fleet, trips, client, employee, dev, auth, vendor, billing_config

app.include_router(auth.router, prefix="/api/v1/auth", tags=["Authentication"])
app.include_router(vendor.router, prefix="/api/v1", tags=["Vendor"])
app.include_router(billing_config.router, prefix="/api/v1", tags=["Billing Configuration"])
app.include_router(package.router, prefix="/api/v1/billing/package", tags=["Package Model"])
app.include_router(trip.router, prefix="/api/v1/billing/trip", tags=["Trip Model"])
app.include_router(hybrid.router, prefix="/api/v1/billing/hybrid", tags=["Hybrid Model"])
app.include_router(billing.router, prefix="/api/v1/billing", tags=["Billing Management"])
app.include_router(payout.router, prefix="/api/v1/payout", tags=["Payouts"])
app.include_router(dashboard.router, prefix="/api/v1/dashboard", tags=["Dashboard"])
app.include_router(fleet.router, prefix="/api/v1/fleet", tags=["Fleet Management (Stub)"])
app.include_router(trips.router, prefix="/api/v1/trips", tags=["Trips (Stub)"])
app.include_router(client.router, prefix="/api/v1/client", tags=["Client Billing"])
app.include_router(employee.router, prefix="/api/v1/employee", tags=["Employee Billing"])
app.include_router(dev.router, prefix="/api/v1/dev", tags=["Development Tools"])


if __name__ == "__main__":
    import uvicorn
    
    uvicorn.run(
        "app.main:app",
        host=settings.HOST,
        port=settings.PORT,
        reload=settings.DEBUG,
        log_level=settings.LOG_LEVEL.lower()
    )
