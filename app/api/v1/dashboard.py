"""
Dashboard API Router
Provides dashboard statistics and summaries for vendors
"""
from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select, func
from typing import Dict, Any
from datetime import datetime, timedelta
from decimal import Decimal

from app.core.database import get_db
from app.models.billing_models import BillingModel, PayoutHistory


router = APIRouter()


@router.get("/vendor/{vendor_id}/today")
async def get_vendor_dashboard_today(
    vendor_id: int,
    db: AsyncSession = Depends(get_db)
) -> Dict[str, Any]:
    """
    Get today's dashboard summary for vendor
    
    Returns trip statistics and payout information for the current day.
    Note: This is a mock implementation until Trip service is integrated.
    """
    # Verify vendor has an active billing model
    result = await db.execute(
        select(BillingModel).where(
            BillingModel.vendor_id == vendor_id,
            BillingModel.is_active == True
        )
    )
    billing_model = result.scalar_one_or_none()
    
    if not billing_model:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="No active billing configuration found for this vendor"
        )
    
    # TODO: This should query the Trip service when available
    # For now, return mock data structure that matches frontend expectations
    today = datetime.utcnow().date()
    
    # Mock trip statistics
    # In production, this would query the Trip service API
    today_trips = {
        "completed": 28,
        "pending": 7,
        "cancelled": 2,
        "total": 37
    }
    
    # Mock payout calculation for today
    # In production, this would be calculated from actual trip data
    today_payout = {
        "totalPayout": 85750,
        "baseAmount": 68000,
        "incentives": 12500,
        "extraCharges": 5250
    }
    
    return {
        "vendor_id": vendor_id,
        "date": today.isoformat(),
        "todayTrips": today_trips,
        "todayPayout": today_payout,
        "note": "Mock data - integrate with Trip service for real-time data"
    }


@router.get("/vendor/{vendor_id}/stats")
async def get_vendor_statistics(
    vendor_id: int,
    period: str = "month",  # month, week, day
    db: AsyncSession = Depends(get_db)
) -> Dict[str, Any]:
    """
    Get vendor statistics for specified period
    
    Returns aggregated statistics from payout history and trip data.
    """
    # Verify vendor exists
    result = await db.execute(
        select(BillingModel).where(
            BillingModel.vendor_id == vendor_id,
            BillingModel.is_active == True
        )
    )
    billing_model = result.scalar_one_or_none()
    
    if not billing_model:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Vendor billing configuration not found"
        )
    
    # Calculate date range based on period
    end_date = datetime.utcnow()
    if period == "day":
        start_date = end_date - timedelta(days=1)
    elif period == "week":
        start_date = end_date - timedelta(days=7)
    else:  # month
        start_date = end_date - timedelta(days=30)
    
    # Get payout statistics from history
    result = await db.execute(
        select(
            func.count(PayoutHistory.id).label("payout_count"),
            func.sum(PayoutHistory.total_payout).label("total_revenue"),
            func.sum(PayoutHistory.trips_count).label("total_trips"),
            func.sum(PayoutHistory.total_km).label("total_km"),
            func.avg(PayoutHistory.total_payout).label("avg_payout")
        )
        .where(
            PayoutHistory.vendor_id == vendor_id,
            PayoutHistory.billing_start_date >= start_date
        )
    )
    stats = result.first()
    
    return {
        "vendor_id": vendor_id,
        "period": period,
        "start_date": start_date.isoformat(),
        "end_date": end_date.isoformat(),
        "statistics": {
            "payout_count": stats.payout_count or 0,
            "total_revenue": float(stats.total_revenue or 0),
            "total_trips": stats.total_trips or 0,
            "total_km": stats.total_km or 0,
            "average_payout": float(stats.avg_payout or 0)
        }
    }
