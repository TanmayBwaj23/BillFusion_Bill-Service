"""
Hybrid Model API Router
CRUD operations and cost calculations for hybrid billing model
"""
from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select
from decimal import Decimal

from app.core.database import get_db
from app.models.billing_models import BillingModel, HybridConfig, BillingModelType
from app.schemas.hybrid_schema import (
    HybridConfigCreate,
    HybridConfigUpdate,
    HybridConfigResponse,
    HybridCalculationRequest,
    HybridCalculationResponse
)
from app.schemas.billing_schema import BillingModelCreate
from app.services.hybrid_calculator import HybridCalculator


router = APIRouter()


@router.post("/", response_model=dict, status_code=status.HTTP_201_CREATED)
async def create_hybrid_model(
    billing_model: BillingModelCreate,
    hybrid_config: HybridConfigCreate,
    db: AsyncSession = Depends(get_db)
):
    """Create a new hybrid billing model"""
    new_billing_model = BillingModel(
        vendor_id=billing_model.vendor_id,
        model_type=BillingModelType.HYBRID,
        contract_id=billing_model.contract_id,
        effective_date=billing_model.effective_date,
        expiry_date=billing_model.expiry_date,
        renewal_terms=billing_model.renewal_terms,
        is_active=True
    )
    
    db.add(new_billing_model)
    await db.flush()
    
    new_hybrid_config = HybridConfig(
        billing_model_id=new_billing_model.id,
        base_package=hybrid_config.base_package,
        included_trips=hybrid_config.included_trips,
        additional_per_trip=hybrid_config.additional_per_trip,
        switch_threshold=hybrid_config.switch_threshold,
        hybrid_discount=hybrid_config.hybrid_discount,
        bulk_trip_discount=hybrid_config.bulk_trip_discount,
        per_km=hybrid_config.per_km
    )
    
    db.add(new_hybrid_config)
    await db.commit()
    await db.refresh(new_billing_model)
    await db.refresh(new_hybrid_config)
    
    return {
        "message": "Hybrid billing model created successfully",
        "billing_model_id": new_billing_model.id,
        "hybrid_config_id": new_hybrid_config.id
    }


@router.get("/{billing_model_id}", response_model=HybridConfigResponse)
async def get_hybrid_config(
    billing_model_id: int,
    db: AsyncSession = Depends(get_db)
):
    """Get hybrid configuration by billing model ID"""
    result = await db.execute(
        select(HybridConfig).where(HybridConfig.billing_model_id == billing_model_id)
    )
    hybrid_config = result.scalar_one_or_none()
    
    if not hybrid_config:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Hybrid configuration not found"
        )
    
    return hybrid_config


@router.put("/{billing_model_id}", response_model=HybridConfigResponse)
async def update_hybrid_config(
    billing_model_id: int,
    hybrid_update: HybridConfigUpdate,
    db: AsyncSession = Depends(get_db)
):
    """Update hybrid configuration"""
    result = await db.execute(
        select(HybridConfig).where(HybridConfig.billing_model_id == billing_model_id)
    )
    hybrid_config = result.scalar_one_or_none()
    
    if not hybrid_config:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Hybrid configuration not found"
        )
    
    update_data = hybrid_update.model_dump(exclude_unset=True)
    for field, value in update_data.items():
        setattr(hybrid_config, field, value)
    
    await db.commit()
    await db.refresh(hybrid_config)
    
    return hybrid_config


@router.delete("/{billing_model_id}", status_code=status.HTTP_204_NO_CONTENT)
async def delete_hybrid_model(
    billing_model_id: int,
    db: AsyncSession = Depends(get_db)
):
    """Delete hybrid billing model (soft delete)"""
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


@router.post("/calculate", response_model=HybridCalculationResponse)
async def calculate_hybrid_cost(
    calculation_request: HybridCalculationRequest,
    billing_model_id: int = None,
    db: AsyncSession = Depends(get_db)
):
    """Calculate hybrid billing cost"""
    if billing_model_id:
        result = await db.execute(
            select(HybridConfig).where(HybridConfig.billing_model_id == billing_model_id)
        )
        hybrid_config = result.scalar_one_or_none()
        
        if not hybrid_config:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail="Hybrid configuration not found"
            )
        
        config = HybridConfigCreate(
            base_package=hybrid_config.base_package,
            included_trips=hybrid_config.included_trips,
            additional_per_trip=hybrid_config.additional_per_trip,
            switch_threshold=hybrid_config.switch_threshold,
            hybrid_discount=hybrid_config.hybrid_discount,
            bulk_trip_discount=hybrid_config.bulk_trip_discount,
            per_km=hybrid_config.per_km
        )
    elif calculation_request.hybrid_config:
        config = calculation_request.hybrid_config
    else:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Either billing_model_id or hybrid_config must be provided"
        )
    
    calculator = HybridCalculator(config)
    result = calculator.calculate(calculation_request)
    
    return result


@router.get("/vendor/{vendor_id}", response_model=HybridConfigResponse)
async def get_vendor_hybrid_config(
    vendor_id: int,
    db: AsyncSession = Depends(get_db)
):
    """Get active hybrid configuration for a vendor"""
    result = await db.execute(
        select(HybridConfig)
        .join(BillingModel)
        .where(
            BillingModel.vendor_id == vendor_id,
            BillingModel.model_type == BillingModelType.HYBRID,
            BillingModel.is_active == True
        )
    )
    hybrid_config = result.scalar_one_or_none()
    
    if not hybrid_config:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="No active hybrid configuration found for this vendor"
        )
    
    return hybrid_config


@router.post("/compare", response_model=dict)
async def compare_with_package(
    trips: int,
    distance: int,
    billing_model_id: int,
    package_monthly_cost: Decimal,
    db: AsyncSession = Depends(get_db)
):
    """Compare hybrid model cost with package model"""
    result = await db.execute(
        select(HybridConfig).where(HybridConfig.billing_model_id == billing_model_id)
    )
    hybrid_config = result.scalar_one_or_none()
    
    if not hybrid_config:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Hybrid configuration not found"
        )
    
    config = HybridConfigCreate(
        base_package=hybrid_config.base_package,
        included_trips=hybrid_config.included_trips,
        additional_per_trip=hybrid_config.additional_per_trip,
        switch_threshold=hybrid_config.switch_threshold,
        hybrid_discount=hybrid_config.hybrid_discount,
        bulk_trip_discount=hybrid_config.bulk_trip_discount,
        per_km=hybrid_config.per_km
    )
    
    calculator = HybridCalculator(config)
    comparison = calculator.compare_with_package_model(
        trips,
        distance,
        package_monthly_cost
    )
    
    return comparison


@router.post("/optimize", response_model=dict)
async def optimize_included_trips(
    avg_monthly_trips: int,
    billing_model_id: int,
    trip_variance: int = 10,
    db: AsyncSession = Depends(get_db)
):
    """Find optimal number of included trips"""
    result = await db.execute(
        select(HybridConfig).where(HybridConfig.billing_model_id == billing_model_id)
    )
    hybrid_config = result.scalar_one_or_none()
    
    if not hybrid_config:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Hybrid configuration not found"
        )
    
    config = HybridConfigCreate(
        base_package=hybrid_config.base_package,
        included_trips=hybrid_config.included_trips,
        additional_per_trip=hybrid_config.additional_per_trip,
        switch_threshold=hybrid_config.switch_threshold,
        hybrid_discount=hybrid_config.hybrid_discount,
        bulk_trip_discount=hybrid_config.bulk_trip_discount,
        per_km=hybrid_config.per_km
    )
    
    calculator = HybridCalculator(config)
    optimization = calculator.find_optimal_included_trips(
        avg_monthly_trips,
        trip_variance
    )
    
    return optimization
