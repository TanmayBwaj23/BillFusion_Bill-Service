"""
Package Model API Router
CRUD operations and cost calculations for package billing model
"""
from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select
from typing import List

from app.core.database import get_db
from app.models.billing_models import BillingModel, PackageConfig, BillingModelType
from app.schemas.package_schema import (
    PackageConfigCreate,
    PackageConfigUpdate,
    PackageConfigResponse,
    PackageCalculationRequest,
    PackageCalculationResponse
)
from app.schemas.billing_schema import BillingModelCreate, BillingModelResponse
from app.services.package_calculator import PackageCalculator


router = APIRouter()


@router.post("/", response_model=dict, status_code=status.HTTP_201_CREATED)
async def create_package_model(
    billing_model: BillingModelCreate,
    package_config: PackageConfigCreate,
    db: AsyncSession = Depends(get_db)
):
    """
    Create a new package billing model
    
    Creates both the billing model record and package configuration
    """
    # Create billing model
    new_billing_model = BillingModel(
        vendor_id=billing_model.vendor_id,
        model_type=BillingModelType.PACKAGE,
        contract_id=billing_model.contract_id,
        effective_date=billing_model.effective_date,
        expiry_date=billing_model.expiry_date,
        renewal_terms=billing_model.renewal_terms,
        is_active=True
    )
    
    db.add(new_billing_model)
    await db.flush()
    
    # Create package configuration
    new_package_config = PackageConfig(
        billing_model_id=new_billing_model.id,
        monthly_fixed=package_config.monthly_fixed,
        included_trips=package_config.included_trips,
        included_km=package_config.included_km,
        overage_per_trip=package_config.overage_per_trip,
        overage_per_km=package_config.overage_per_km,
        peak_hour_multiplier=package_config.peak_hour_multiplier,
        weekend_multiplier=package_config.weekend_multiplier,
        night_shift_bonus=package_config.night_shift_bonus,
        holiday_multiplier=package_config.holiday_multiplier
    )
    
    db.add(new_package_config)
    await db.commit()
    await db.refresh(new_billing_model)
    await db.refresh(new_package_config)
    
    return {
        "message": "Package billing model created successfully",
        "billing_model_id": new_billing_model.id,
        "package_config_id": new_package_config.id
    }


@router.get("/{billing_model_id}", response_model=PackageConfigResponse)
async def get_package_config(
    billing_model_id: int,
    db: AsyncSession = Depends(get_db)
):
    """Get package configuration by billing model ID"""
    result = await db.execute(
        select(PackageConfig).where(PackageConfig.billing_model_id == billing_model_id)
    )
    package_config = result.scalar_one_or_none()
    
    if not package_config:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Package configuration not found"
        )
    
    return package_config


@router.put("/{billing_model_id}", response_model=PackageConfigResponse)
async def update_package_config(
    billing_model_id: int,
    package_update: PackageConfigUpdate,
    db: AsyncSession = Depends(get_db)
):
    """Update package configuration"""
    result = await db.execute(
        select(PackageConfig).where(PackageConfig.billing_model_id == billing_model_id)
    )
    package_config = result.scalar_one_or_none()
    
    if not package_config:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Package configuration not found"
        )
    
    # Update only provided fields
    update_data = package_update.model_dump(exclude_unset=True)
    for field, value in update_data.items():
        setattr(package_config, field, value)
    
    await db.commit()
    await db.refresh(package_config)
    
    return package_config


@router.delete("/{billing_model_id}", status_code=status.HTTP_204_NO_CONTENT)
async def delete_package_model(
    billing_model_id: int,
    db: AsyncSession = Depends(get_db)
):
    """Delete package billing model (soft delete by deactivating)"""
    result = await db.execute(
        select(BillingModel).where(BillingModel.id == billing_model_id)
    )
    billing_model = result.scalar_one_or_none()
    
    if not billing_model:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Billing model not found"
        )
    
    # Soft delete
    billing_model.is_active = False
    await db.commit()
    
    return None


@router.post("/calculate", response_model=PackageCalculationResponse)
async def calculate_package_cost(
    calculation_request: PackageCalculationRequest,
    billing_model_id: int = None,
    db: AsyncSession = Depends(get_db)
):
    """
    Calculate package billing cost
    
    Can use existing billing model or simulate with provided config
    """
    if billing_model_id:
        # Use existing configuration
        result = await db.execute(
            select(PackageConfig).where(PackageConfig.billing_model_id == billing_model_id)
        )
        package_config = result.scalar_one_or_none()
        
        if not package_config:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail="Package configuration not found"
            )
        
        # Convert to Pydantic model for calculator
        config = PackageConfigCreate(
            monthly_fixed=package_config.monthly_fixed,
            included_trips=package_config.included_trips,
            included_km=package_config.included_km,
            overage_per_trip=package_config.overage_per_trip,
            overage_per_km=package_config.overage_per_km,
            peak_hour_multiplier=package_config.peak_hour_multiplier,
            weekend_multiplier=package_config.weekend_multiplier,
            night_shift_bonus=package_config.night_shift_bonus,
            holiday_multiplier=package_config.holiday_multiplier
        )
    elif calculation_request.package_config:
        # Use provided configuration for simulation
        config = calculation_request.package_config
    else:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Either billing_model_id or package_config must be provided"
        )
    
    # Calculate cost
    calculator = PackageCalculator(config)
    result = calculator.calculate(calculation_request)
    
    return result


@router.get("/vendor/{vendor_id}", response_model=PackageConfigResponse)
async def get_vendor_package_config(
    vendor_id: int,
    db: AsyncSession = Depends(get_db)
):
    """Get active package configuration for a vendor"""
    result = await db.execute(
        select(PackageConfig)
        .join(BillingModel)
        .where(
            BillingModel.vendor_id == vendor_id,
            BillingModel.model_type == BillingModelType.PACKAGE,
            BillingModel.is_active == True
        )
    )
    package_config = result.scalar_one_or_none()
    
    if not package_config:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="No active package configuration found for this vendor"
        )
    
    return package_config


@router.post("/estimate", response_model=dict)
async def estimate_monthly_cost(
    avg_trips: int,
    avg_distance: int,
    billing_model_id: int,
    peak_percentage: float = 0.2,
    weekend_percentage: float = 0.15,
    night_percentage: float = 0.1,
    holiday_percentage: float = 0.05,
    db: AsyncSession = Depends(get_db)
):
    """
    Estimate monthly cost based on average usage patterns
    """
    result = await db.execute(
        select(PackageConfig).where(PackageConfig.billing_model_id == billing_model_id)
    )
    package_config = result.scalar_one_or_none()
    
    if not package_config:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Package configuration not found"
        )
    
    config = PackageConfigCreate(
        monthly_fixed=package_config.monthly_fixed,
        included_trips=package_config.included_trips,
        included_km=package_config.included_km,
        overage_per_trip=package_config.overage_per_trip,
        overage_per_km=package_config.overage_per_km,
        peak_hour_multiplier=package_config.peak_hour_multiplier,
        weekend_multiplier=package_config.weekend_multiplier,
        night_shift_bonus=package_config.night_shift_bonus,
        holiday_multiplier=package_config.holiday_multiplier
    )
    
    calculator = PackageCalculator(config)
    estimate = calculator.estimate_monthly_cost(
        avg_trips,
        avg_distance,
        peak_percentage,
        weekend_percentage,
        night_percentage,
        holiday_percentage
    )
    
    return estimate
