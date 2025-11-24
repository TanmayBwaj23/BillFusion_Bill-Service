"""
Payout API Router
Payout calculation, history, and statement generation
"""
from fastapi import APIRouter, Depends, HTTPException, status, Query
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select, and_, desc
from typing import List, Optional
from datetime import datetime
from decimal import Decimal

from app.core.database import get_db
from app.models.billing_models import PayoutHistory, PayoutStatus, BillingModel
from app.schemas.billing_schema import PayoutHistoryResponse


router = APIRouter()


@router.get("/current/{vendor_id}", response_model=dict)
async def get_current_month_payout(
    vendor_id: int,
    db: AsyncSession = Depends(get_db)
):
    """
    Get current month payout details for a vendor
    
    This would typically calculate from trip data
    For now, returns a mock structure
    """
    # Get current month
    current_month = datetime.utcnow().strftime("%Y-%m")
    
    # In production, this would:
    # 1. Fetch trip data for the current month
    # 2. Get billing configuration
    # 3. Calculate payout using appropriate calculator
    # 4. Return detailed breakdown
    
    # Mock data structure for now
    return {
        "vendor_id": vendor_id,
        "billing_month": current_month,
        "total_payout": 285750,
        "base_amount": 220000,
        "incentives": 45500,
        "extra_charges": 20250,
        "penalties_deducted": 0,
        "trips_count": 127,
        "total_km": 1850,
        "total_hours": 190.5,
        "payout_status": "pending",
        "breakdown": {
            "base_calculation": {
                "monthly_fixed": 220000,
                "included_trips": 40,
                "included_km": 800,
                "overage_trips": 87,
                "overage_km": 1050
            },
            "incentives": {
                "extra_km": 12750,
                "extra_hours": 15200,
                "night_trips": 8500,
                "performance_bonus": 9050
            },
            "multipliers_applied": {
                "peak_hour": 8250,
                "weekend": 6500,
                "holiday": 5500
            }
        }
    }


@router.get("/history/{vendor_id}", response_model=List[PayoutHistoryResponse])
async def get_payout_history(
    vendor_id: int,
    limit: int = 12,
    offset: int = 0,
    status_filter: Optional[PayoutStatus] = None,
    db: AsyncSession = Depends(get_db)
):
    """Get payout history for a vendor"""
    query = select(PayoutHistory).where(PayoutHistory.vendor_id == vendor_id)
    
    if status_filter:
        query = query.where(PayoutHistory.payout_status == status_filter)
    
    query = query.order_by(desc(PayoutHistory.billing_month))
    query = query.offset(offset).limit(limit)
    
    result = await db.execute(query)
    payouts = result.scalars().all()
    
    return payouts


@router.post("/calculate", response_model=dict)
async def calculate_payout(
    vendor_id: int,
    billing_month: str,
    db: AsyncSession = Depends(get_db)
):
    """
    Calculate payout for a specific month
    
    In production, this would:
    1. Fetch all trips for the month
    2. Get billing configuration
    3. Apply calculator logic
    4. Calculate incentives and penalties
    5. Store in PayoutHistory
    6. Return detailed breakdown
    """
    # Verify billing model exists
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
            detail="No active billing model found for this vendor"
        )
    
    # Mock calculation for now
    return {
        "message": "Payout calculation completed",
        "vendor_id": vendor_id,
        "billing_month": billing_month,
        "total_payout": 285750,
        "calculation_timestamp": datetime.utcnow().isoformat(),
        "next_steps": "Payout will be processed on the 5th of next month"
    }


@router.get("/statement/{payout_id}", response_model=PayoutHistoryResponse)
async def get_payout_statement(
    payout_id: int,
    db: AsyncSession = Depends(get_db)
):
    """Get detailed payout statement"""
    result = await db.execute(
        select(PayoutHistory).where(PayoutHistory.id == payout_id)
    )
    payout = result.scalar_one_or_none()
    
    if not payout:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Payout statement not found"
        )
    
    return payout


@router.get("/summary/{vendor_id}")
async def get_payout_summary(
    vendor_id: int,
    months: int = 6,
    db: AsyncSession = Depends(get_db)
):
    """Get payout summary for last N months"""
    result = await db.execute(
        select(PayoutHistory)
        .where(PayoutHistory.vendor_id == vendor_id)
        .order_by(desc(PayoutHistory.billing_month))
        .limit(months)
    )
    payouts = result.scalars().all()
    
    if not payouts:
        return {
            "vendor_id": vendor_id,
            "months_analyzed": 0,
            "summary": "No payout history found"
        }
    
    # Calculate summary statistics
    total_payout = sum(float(p.total_payout) for p in payouts)
    avg_payout = total_payout / len(payouts)
    total_trips = sum(p.trips_count for p in payouts)
    
    return {
        "vendor_id": vendor_id,
        "months_analyzed": len(payouts),
        "total_payout": total_payout,
        "average_monthly_payout": avg_payout,
        "total_trips": total_trips,
        "average_trips_per_month": total_trips / len(payouts),
        "payouts": [
            {
                "month": p.billing_month,
                "amount": float(p.total_payout),
                "trips": p.trips_count,
                "status": p.payout_status.value
            }
            for p in payouts
        ]
    }


@router.get("/vendor/{vendor_id}/incentive-breakdown")
async def get_incentive_breakdown(
    vendor_id: int,
    month: Optional[str] = None,
    db: AsyncSession = Depends(get_db)
):
    """
    Get detailed incentive breakdown for visualization
    
    Returns breakdown of incentives by category for chart display.
    If month is not specified, returns current month data.
    """
    # Get current month if not specified
    if not month:
        month = datetime.utcnow().strftime("%Y-%m")
    
    # Get payout for the specified month
    result = await db.execute(
        select(PayoutHistory).where(
            PayoutHistory.vendor_id == vendor_id,
            PayoutHistory.billing_month == month
        )
    )
    payout = result.scalar_one_or_none()
    
    if not payout:
        # Return mock structure if no payout found
        return {
            "vendor_id": vendor_id,
            "billing_month": month,
            "total_incentives": 0,
            "breakdown": {
                "extraKm": 0,
                "extraHours": 0,
                "nightTrips": 0,
                "holidayTrips": 0,
                "performanceBonus": 0
            },
            "note": "No payout data found for this month"
        }
    
    # Extract incentive breakdown from payout breakdown JSON
    incentive_data = {}
    if payout.breakdown and "incentives_breakdown" in payout.breakdown:
        incentive_data = payout.breakdown["incentives_breakdown"]
    
    # Return formatted breakdown
    return {
        "vendor_id": vendor_id,
        "billing_month": month,
        "total_incentives": float(payout.incentives),
        "breakdown": {
            "extraKm": float(incentive_data.get("extra_km", 0)),
            "extraHours": float(incentive_data.get("extra_hours", 0)),
            "nightTrips": float(incentive_data.get("night_trips", 0)),
            "holidayTrips": float(incentive_data.get("holiday_trips", 0)),
            "performanceBonus": float(incentive_data.get("performance", 0))
        }
    }



@router.put("/{payout_id}/status")
async def update_payout_status(
    payout_id: int,
    new_status: PayoutStatus,
    payment_reference: Optional[str] = None,
    db: AsyncSession = Depends(get_db)
):
    """Update payout status (admin)"""
    result = await db.execute(
        select(PayoutHistory).where(PayoutHistory.id == payout_id)
    )
    payout = result.scalar_one_or_none()
    
    if not payout:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Payout not found"
        )
    
    payout.payout_status = new_status
    
    if new_status == PayoutStatus.PAID:
        payout.paid_date = datetime.utcnow()
        if payment_reference:
            payout.payment_reference = payment_reference
    
    await db.commit()
    await db.refresh(payout)
    
    return {
        "message": "Payout status updated",
        "payout_id": payout_id,
        "new_status": new_status.value,
        "paid_date": payout.paid_date.isoformat() if payout.paid_date else None
    }
