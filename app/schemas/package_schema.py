"""
Package Model Schemas - Request/Response validation
"""
from pydantic import BaseModel, Field, ConfigDict
from typing import Optional
from datetime import datetime
from decimal import Decimal


class PackageConfigBase(BaseModel):
    """Base schema for package configuration"""
    monthly_fixed: Decimal = Field(..., gt=0, description="Base monthly cost")
    included_trips: int = Field(..., ge=0, description="Number of trips included")
    included_km: int = Field(..., ge=0, description="Kilometers included")
    overage_per_trip: Decimal = Field(..., ge=0, description="Rate for extra trips")
    overage_per_km: Decimal = Field(..., ge=0, description="Rate for extra km")
    peak_hour_multiplier: Decimal = Field(default=Decimal("1.0"), ge=1.0, le=5.0)
    weekend_multiplier: Decimal = Field(default=Decimal("1.0"), ge=1.0, le=5.0)
    night_shift_bonus: Decimal = Field(default=Decimal("0.0"), ge=0)
    holiday_multiplier: Decimal = Field(default=Decimal("1.0"), ge=1.0, le=5.0)


class PackageConfigCreate(PackageConfigBase):
    """Schema for creating package configuration"""
    pass


class PackageConfigUpdate(BaseModel):
    """Schema for updating package configuration"""
    monthly_fixed: Optional[Decimal] = Field(None, gt=0)
    included_trips: Optional[int] = Field(None, ge=0)
    included_km: Optional[int] = Field(None, ge=0)
    overage_per_trip: Optional[Decimal] = Field(None, ge=0)
    overage_per_km: Optional[Decimal] = Field(None, ge=0)
    peak_hour_multiplier: Optional[Decimal] = Field(None, ge=1.0, le=5.0)
    weekend_multiplier: Optional[Decimal] = Field(None, ge=1.0, le=5.0)
    night_shift_bonus: Optional[Decimal] = Field(None, ge=0)
    holiday_multiplier: Optional[Decimal] = Field(None, ge=1.0, le=5.0)


class PackageConfigResponse(PackageConfigBase):
    """Schema for package configuration response"""
    id: int
    billing_model_id: int
    created_at: datetime
    updated_at: datetime
    
    model_config = ConfigDict(from_attributes=True)


class PackageCalculationRequest(BaseModel):
    """Request schema for package cost calculation"""
    trips: int = Field(..., ge=0, description="Number of trips")
    distance: int = Field(..., ge=0, description="Total distance in km")
    peak_hours_trips: int = Field(default=0, ge=0, description="Trips during peak hours")
    weekend_trips: int = Field(default=0, ge=0, description="Trips on weekends")
    night_trips: int = Field(default=0, ge=0, description="Night shift trips")
    holiday_trips: int = Field(default=0, ge=0, description="Holiday trips")
    
    # Package config (if simulating without existing model)
    package_config: Optional[PackageConfigCreate] = None


class PackageCalculationResponse(BaseModel):
    """Response schema for package cost calculation"""
    total_cost: Decimal = Field(..., description="Total calculated cost")
    base_cost: Decimal = Field(..., description="Base monthly cost")
    overage_trips_cost: Decimal = Field(..., description="Cost for overage trips")
    overage_km_cost: Decimal = Field(..., description="Cost for overage km")
    peak_hour_adjustment: Decimal = Field(..., description="Peak hour adjustments")
    weekend_adjustment: Decimal = Field(..., description="Weekend adjustments")
    night_shift_bonus: Decimal = Field(..., description="Night shift bonuses")
    holiday_adjustment: Decimal = Field(..., description="Holiday adjustments")
    
    # Breakdown details
    breakdown: dict = Field(..., description="Detailed calculation breakdown")
    
    # Summary
    total_trips: int
    included_trips: int
    overage_trips: int
    total_km: int
    included_km: int
    overage_km: int
