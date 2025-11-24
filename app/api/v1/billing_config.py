"""
Billing Model Configuration endpoints for vendors
"""
from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select
from sqlalchemy.orm import selectinload
from typing import List

from app.core.database import get_db
from app.utils.auth_utils import get_current_user
from app.models.user_models import User, UserRole
from app.models.billing_models import (
    BillingModel, PackageConfig, TripConfig, HybridConfig,
    IncentiveRule, Penalty, BillingCap, BillingModelType
)

router = APIRouter(prefix="/vendor/billing", tags=["vendor-billing"])


@router.get("/models")
async def get_billing_models(
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db)
):
    """Get all billing models for the vendor"""
    if current_user.role != UserRole.VENDOR:
        raise HTTPException(status_code=403, detail="Vendor role required")
    
    vendor_id = current_user.id
    
    # Fetch all billing models with related data
    query = select(BillingModel).where(
        BillingModel.vendor_id == vendor_id
    ).options(
        selectinload(BillingModel.package_config),
        selectinload(BillingModel.trip_config),
        selectinload(BillingModel.hybrid_config),
        selectinload(BillingModel.caps),
        selectinload(BillingModel.incentive_rules),
        selectinload(BillingModel.penalties)
    ).order_by(BillingModel.id)
    
    result = await db.execute(query)
    models = result.scalars().all()
    
    response = []
    for model in models:
        model_data = {
            "id": model.id,
            "model_type": model.model_type.value,
            "contract_id": model.contract_id,
            "effective_date": model.effective_date.isoformat() if model.effective_date else None,
            "renewal_date": model.expiry_date.isoformat() if model.expiry_date else None,
            "is_active": model.is_active,
            "is_default": model.is_default
        }
        
        # Add model-specific configuration
        if model.model_type == BillingModelType.PACKAGE and model.package_config:
            pc = model.package_config
            model_data["details"] = {
                "monthly_fixed": float(pc.monthly_fixed),
                "included_trips": pc.included_trips,
                "included_km": pc.included_km,
                "overage_per_trip": float(pc.overage_per_trip),
                "overage_per_km": float(pc.overage_per_km),
                "peak_hour_multiplier": float(pc.peak_hour_multiplier),
                "weekend_multiplier": float(pc.weekend_multiplier),
                "night_shift_bonus": float(pc.night_shift_bonus),
                "holiday_multiplier": float(pc.holiday_multiplier)
            }
        elif model.model_type == BillingModelType.TRIP and model.trip_config:
            tc = model.trip_config
            model_data["details"] = {
                "per_trip": float(tc.per_trip),
                "per_km": float(tc.per_km),
                "per_hour": float(tc.per_hour),
                "minimum_fare": float(tc.minimum_fare),
                "peak_hour_multiplier": float(tc.peak_hour_multiplier),
                "weekend_multiplier": float(tc.weekend_multiplier),
                "waiting_charges": float(tc.waiting_charges),
                "cancellation_fee": float(tc.cancellation_fee)
            }
        elif model.model_type == BillingModelType.HYBRID and model.hybrid_config:
            hc = model.hybrid_config
            model_data["details"] = {
                "base_package": float(hc.base_package),
                "included_trips": hc.included_trips,
                "additional_per_trip": float(hc.additional_per_trip),
                "switch_threshold": hc.switch_threshold,
                "hybrid_discount": float(hc.hybrid_discount),
                "bulk_trip_discount": float(hc.bulk_trip_discount),
                "per_km": float(hc.per_km)
            }
        
        # Add caps
        if model.caps:
            model_data["caps"] = {
                "max_trips_per_day": model.caps.max_trips_per_day,
                "max_km_per_trip": model.caps.max_km_per_trip,
                "max_hours_per_trip": model.caps.max_hours_per_trip,
                "vehicle_capacity_limit": model.caps.vehicle_capacity_limit
            }
        
        # Add incentive rules
        model_data["incentive_rules"] = [
            {
                "id": rule.id,
                "rule_name": rule.rule_name,
                "rule_type": rule.rule_type,
                "parameters": rule.parameters,
                "description": rule.description
            }
            for rule in model.incentive_rules
        ]
        
        # Add penalties
        model_data["penalties"] = [
            {
                "id": penalty.id,
                "penalty_type": penalty.penalty_type,
                "penalty_name": penalty.penalty_name,
                "amount": float(penalty.amount),
                "threshold": penalty.threshold,
                "threshold_unit": penalty.threshold_unit,
                "description": penalty.description
            }
            for penalty in model.penalties
        ]
        
        response.append(model_data)
    
    return response


@router.put("/models/{model_type}")
async def update_billing_model(
    model_type: str,
    update_data: dict,
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db)
):
    """Update a specific billing model configuration"""
    if current_user.role != UserRole.VENDOR:
        raise HTTPException(status_code=403, detail="Vendor role required")
    
    vendor_id = current_user.id
    
    # Validate model_type
    try:
        model_type_enum = BillingModelType(model_type.lower())
    except ValueError:
        raise HTTPException(status_code=400, detail="Invalid model type")
    
    # Fetch the billing model
    query = select(BillingModel).where(
        BillingModel.vendor_id == vendor_id,
        BillingModel.model_type == model_type_enum
    ).options(
        selectinload(BillingModel.package_config),
        selectinload(BillingModel.trip_config),
        selectinload(BillingModel.hybrid_config),
        selectinload(BillingModel.caps)
    )
    
    result = await db.execute(query)
    model = result.scalar_one_or_none()
    
    if not model:
        raise HTTPException(status_code=404, detail="Billing model not found")
    
    # Update model-specific configuration
    if "details" in update_data:
        details = update_data["details"]
        
        if model_type_enum == BillingModelType.PACKAGE and model.package_config:
            pc = model.package_config
            pc.monthly_fixed = details.get("monthly_fixed", pc.monthly_fixed)
            pc.included_trips = details.get("included_trips", pc.included_trips)
            pc.included_km = details.get("included_km", pc.included_km)
            pc.overage_per_trip = details.get("overage_per_trip", pc.overage_per_trip)
            pc.overage_per_km = details.get("overage_per_km", pc.overage_per_km)
            pc.peak_hour_multiplier = details.get("peak_hour_multiplier", pc.peak_hour_multiplier)
            pc.weekend_multiplier = details.get("weekend_multiplier", pc.weekend_multiplier)
            pc.night_shift_bonus = details.get("night_shift_bonus", pc.night_shift_bonus)
            pc.holiday_multiplier = details.get("holiday_multiplier", pc.holiday_multiplier)
            
        elif model_type_enum == BillingModelType.TRIP and model.trip_config:
            tc = model.trip_config
            tc.per_trip = details.get("per_trip", tc.per_trip)
            tc.per_km = details.get("per_km", tc.per_km)
            tc.per_hour = details.get("per_hour", tc.per_hour)
            tc.minimum_fare = details.get("minimum_fare", tc.minimum_fare)
            tc.peak_hour_multiplier = details.get("peak_hour_multiplier", tc.peak_hour_multiplier)
            tc.weekend_multiplier = details.get("weekend_multiplier", tc.weekend_multiplier)
            tc.waiting_charges = details.get("waiting_charges", tc.waiting_charges)
            tc.cancellation_fee = details.get("cancellation_fee", tc.cancellation_fee)
            
        elif model_type_enum == BillingModelType.HYBRID and model.hybrid_config:
            hc = model.hybrid_config
            hc.base_package = details.get("base_package", hc.base_package)
            hc.included_trips = details.get("included_trips", hc.included_trips)
            hc.additional_per_trip = details.get("additional_per_trip", hc.additional_per_trip)
            hc.switch_threshold = details.get("switch_threshold", hc.switch_threshold)
            hc.hybrid_discount = details.get("hybrid_discount", hc.hybrid_discount)
            hc.bulk_trip_discount = details.get("bulk_trip_discount", hc.bulk_trip_discount)
            hc.per_km = details.get("per_km", hc.per_km)
    
    # Update caps if provided
    if "caps" in update_data and model.caps:
        caps_data = update_data["caps"]
        model.caps.max_trips_per_day = caps_data.get("max_trips_per_day", model.caps.max_trips_per_day)
        model.caps.max_km_per_trip = caps_data.get("max_km_per_trip", model.caps.max_km_per_trip)
        model.caps.max_hours_per_trip = caps_data.get("max_hours_per_trip", model.caps.max_hours_per_trip)
        model.caps.vehicle_capacity_limit = caps_data.get("vehicle_capacity_limit", model.caps.vehicle_capacity_limit)
    
    # Commit changes
    await db.commit()
    await db.refresh(model)
    
    return {"message": "Billing model updated successfully", "model_type": model_type}
