"""
Trip Model Schemas - Request/Response validation
"""
from pydantic import BaseModel, Field, ConfigDict
from typing import Optional
from datetime import datetime
from decimal import Decimal


class TripConfigBase(BaseModel):
    """Base schema for trip configuration"""
    per_trip: Decimal = Field(..., gt=0, description="Base rate per trip")
    per_km: Decimal = Field(..., gt=0, description="Base rate per km")
    per_hour: Decimal = Field(default=Decimal("0.0"), ge=0, description="Rate per hour")
    minimum_fare: Decimal = Field(default=Decimal("0.0"), ge=0, description="Minimum fare per trip")
    peak_hour_multiplier: Decimal = Field(default=Decimal("1.0"), ge=1.0, le=5.0)
    weekend_multiplier: Decimal = Field(default=Decimal("1.0"), ge=1.0, le=5.0)
    waiting_charges: Decimal = Field(default=Decimal("0.0"), ge=0, description="Per minute waiting charges")
    cancellation_fee: Decimal = Field(default=Decimal("0.0"), ge=0)


class TripConfigCreate(TripConfigBase):
    """Schema for creating trip configuration"""
    pass


class TripConfigUpdate(BaseModel):
    """Schema for updating trip configuration"""
    per_trip: Optional[Decimal] = Field(None, gt=0)
    per_km: Optional[Decimal] = Field(None, gt=0)
    per_hour: Optional[Decimal] = Field(None, ge=0)
    minimum_fare: Optional[Decimal] = Field(None, ge=0)
    peak_hour_multiplier: Optional[Decimal] = Field(None, ge=1.0, le=5.0)
    weekend_multiplier: Optional[Decimal] = Field(None, ge=1.0, le=5.0)
    waiting_charges: Optional[Decimal] = Field(None, ge=0)
    cancellation_fee: Optional[Decimal] = Field(None, ge=0)


class TripConfigResponse(TripConfigBase):
    """Schema for trip configuration response"""
    id: int
    billing_model_id: int
    created_at: datetime
    updated_at: datetime
    
    model_config = ConfigDict(from_attributes=True)


class TripCalculationRequest(BaseModel):
    """Request schema for trip cost calculation"""
    trips: int = Field(..., ge=0, description="Number of trips")
    total_distance: int = Field(..., ge=0, description="Total distance in km")
    total_hours: Decimal = Field(default=Decimal("0.0"), ge=0, description="Total hours")
    peak_hours_trips: int = Field(default=0, ge=0)
    weekend_trips: int = Field(default=0, ge=0)
    waiting_minutes: int = Field(default=0, ge=0, description="Total waiting minutes")
    cancelled_trips: int = Field(default=0, ge=0)
    
    # Trip config (if simulating without existing model)
    trip_config: Optional[TripConfigCreate] = None


class TripCalculationResponse(BaseModel):
    """Response schema for trip cost calculation"""
    total_cost: Decimal = Field(..., description="Total calculated cost")
    base_trip_cost: Decimal = Field(..., description="Base trip charges")
    base_km_cost: Decimal = Field(..., description="Base km charges")
    hour_cost: Decimal = Field(..., description="Hour-based charges")
    peak_hour_adjustment: Decimal = Field(..., description="Peak hour adjustments")
    weekend_adjustment: Decimal = Field(..., description="Weekend adjustments")
    waiting_charges: Decimal = Field(..., description="Waiting charges")
    cancellation_charges: Decimal = Field(..., description="Cancellation fees")
    minimum_fare_applied: int = Field(..., description="Number of trips with minimum fare")
    
    # Breakdown details
    breakdown: dict = Field(..., description="Detailed calculation breakdown")
    
    # Summary
    total_trips: int
    total_km: int
    total_hours: Decimal
    average_per_trip: Decimal
