"""
Trip Model API Router
CRUD operations and cost calculations for trip billing model
"""
from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select
from decimal import Decimal

from app.core.database import get_db
from app.models.billing_models import BillingModel, TripConfig, BillingModelType
from app.schemas.trip_schema import (
    TripConfigCreate,
    TripConfigUpdate,
    TripConfigResponse,
    TripCalculationRequest,
    TripCalculationResponse
)
from app.schemas.billing_schema import BillingModelCreate
from app.services.trip_calculator import TripCalculator


router = APIRouter()


@router.post("/", response_model=dict, status_code=status.HTTP_201_CREATED)
async def create_trip_model(
    billing_model: BillingModelCreate,
    trip_config: TripConfigCreate,
    db: AsyncSession = Depends(get_db)
):
    """Create a new trip billing model"""
    new_billing_model = BillingModel(
        vendor_id=billing_model.vendor_id,
        model_type=BillingModelType.TRIP,
        contract_id=billing_model.contract_id,
        effective_date=billing_model.effective_date,
        expiry_date=billing_model.expiry_date,
        renewal_terms=billing_model.renewal_terms,
        is_active=True
    )
    
    db.add(new_billing_model)
    await db.flush()
    
    new_trip_config = TripConfig(
        billing_model_id=new_billing_model.id,
        per_trip=trip_config.per_trip,
        per_km=trip_config.per_km,
        per_hour=trip_config.per_hour,
        minimum_fare=trip_config.minimum_fare,
        peak_hour_multiplier=trip_config.peak_hour_multiplier,
        weekend_multiplier=trip_config.weekend_multiplier,
        waiting_charges=trip_config.waiting_charges,
        cancellation_fee=trip_config.cancellation_fee
    )
    
    db.add(new_trip_config)
    await db.commit()
    await db.refresh(new_billing_model)
    await db.refresh(new_trip_config)
    
    return {
        "message": "Trip billing model created successfully",
        "billing_model_id": new_billing_model.id,
        "trip_config_id": new_trip_config.id
    }


@router.get("/{billing_model_id}", response_model=TripConfigResponse)
async def get_trip_config(
    billing_model_id: int,
    db: AsyncSession = Depends(get_db)
):
    """Get trip configuration by billing model ID"""
    result = await db.execute(
        select(TripConfig).where(TripConfig.billing_model_id == billing_model_id)
    )
    trip_config = result.scalar_one_or_none()
    
    if not trip_config:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Trip configuration not found"
        )
    
    return trip_config


@router.put("/{billing_model_id}", response_model=TripConfigResponse)
async def update_trip_config(
    billing_model_id: int,
    trip_update: TripConfigUpdate,
    db: AsyncSession = Depends(get_db)
):
    """Update trip configuration"""
    result = await db.execute(
        select(TripConfig).where(TripConfig.billing_model_id == billing_model_id)
    )
    trip_config = result.scalar_one_or_none()
    
    if not trip_config:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Trip configuration not found"
        )
    
    update_data = trip_update.model_dump(exclude_unset=True)
    for field, value in update_data.items():
        setattr(trip_config, field, value)
    
    await db.commit()
    await db.refresh(trip_config)
    
    return trip_config


@router.delete("/{billing_model_id}", status_code=status.HTTP_204_NO_CONTENT)
async def delete_trip_model(
    billing_model_id: int,
    db: AsyncSession = Depends(get_db)
):
    """Delete trip billing model (soft delete)"""
    result = await db.execute(
        select(BillingModel).where(BillingModel.id == billing_model_id)
    )
    billing_model = result.scalar_one_or_none()
    
    if not billing_model:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Billing model not found"
        )
    
    billing_model.is_active = False
    await db.commit()
    
    return None


@router.post("/calculate", response_model=TripCalculationResponse)
async def calculate_trip_cost(
    calculation_request: TripCalculationRequest,
    billing_model_id: int = None,
    db: AsyncSession = Depends(get_db)
):
    """Calculate trip billing cost"""
    if billing_model_id:
        result = await db.execute(
            select(TripConfig).where(TripConfig.billing_model_id == billing_model_id)
        )
        trip_config = result.scalar_one_or_none()
        
        if not trip_config:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail="Trip configuration not found"
            )
        
        config = TripConfigCreate(
            per_trip=trip_config.per_trip,
            per_km=trip_config.per_km,
            per_hour=trip_config.per_hour,
            minimum_fare=trip_config.minimum_fare,
            peak_hour_multiplier=trip_config.peak_hour_multiplier,
            weekend_multiplier=trip_config.weekend_multiplier,
            waiting_charges=trip_config.waiting_charges,
            cancellation_fee=trip_config.cancellation_fee
        )
    elif calculation_request.trip_config:
        config = calculation_request.trip_config
    else:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Either billing_model_id or trip_config must be provided"
        )
    
    calculator = TripCalculator(config)
    result = calculator.calculate(calculation_request)
    
    return result


@router.get("/vendor/{vendor_id}", response_model=TripConfigResponse)
async def get_vendor_trip_config(
    vendor_id: int,
    db: AsyncSession = Depends(get_db)
):
    """Get active trip configuration for a vendor"""
    result = await db.execute(
        select(TripConfig)
        .join(BillingModel)
        .where(
            BillingModel.vendor_id == vendor_id,
            BillingModel.model_type == BillingModelType.TRIP,
            BillingModel.is_active == True
        )
    )
    trip_config = result.scalar_one_or_none()
    
    if not trip_config:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="No active trip configuration found for this vendor"
        )
    
    return trip_config


@router.post("/calculate-single", response_model=dict)
async def calculate_single_trip(
    distance_km: int,
    billing_model_id: int,
    duration_hours: Decimal = Decimal("0.0"),
    is_peak_hour: bool = False,
    is_weekend: bool = False,
    waiting_minutes: int = 0,
    db: AsyncSession = Depends(get_db)
):
    """Calculate cost for a single trip"""
    result = await db.execute(
        select(TripConfig).where(TripConfig.billing_model_id == billing_model_id)
    )
    trip_config = result.scalar_one_or_none()
    
    if not trip_config:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Trip configuration not found"
        )
    
    config = TripConfigCreate(
        per_trip=trip_config.per_trip,
        per_km=trip_config.per_km,
        per_hour=trip_config.per_hour,
        minimum_fare=trip_config.minimum_fare,
        peak_hour_multiplier=trip_config.peak_hour_multiplier,
        weekend_multiplier=trip_config.weekend_multiplier,
        waiting_charges=trip_config.waiting_charges,
        cancellation_fee=trip_config.cancellation_fee
    )
    
    calculator = TripCalculator(config)
    cost_details = calculator.calculate_single_trip_cost(
        distance_km,
        duration_hours,
        is_peak_hour,
        is_weekend,
        waiting_minutes
    )
    
    return cost_details
