"""
Hybrid Model Schemas - Request/Response validation
"""
from pydantic import BaseModel, Field, ConfigDict
from typing import Optional
from datetime import datetime
from decimal import Decimal


class HybridConfigBase(BaseModel):
    """Base schema for hybrid configuration"""
    base_package: Decimal = Field(..., gt=0, description="Base package cost")
    included_trips: int = Field(..., ge=0, description="Trips included in base package")
    additional_per_trip: Decimal = Field(..., gt=0, description="Rate for additional trips")
    switch_threshold: int = Field(default=0, ge=0, description="Trips threshold for model switch")
    hybrid_discount: Decimal = Field(default=Decimal("0.0"), ge=0, le=1, description="Overage discount (0-1)")
    bulk_trip_discount: Decimal = Field(default=Decimal("0.0"), ge=0, le=1, description="Bulk trip discount (0-1)")
    per_km: Decimal = Field(default=Decimal("0.0"), ge=0, description="Optional per-km rate")


class HybridConfigCreate(HybridConfigBase):
    """Schema for creating hybrid configuration"""
    pass


class HybridConfigUpdate(BaseModel):
    """Schema for updating hybrid configuration"""
    base_package: Optional[Decimal] = Field(None, gt=0)
    included_trips: Optional[int] = Field(None, ge=0)
    additional_per_trip: Optional[Decimal] = Field(None, gt=0)
    switch_threshold: Optional[int] = Field(None, ge=0)
    hybrid_discount: Optional[Decimal] = Field(None, ge=0, le=1)
    bulk_trip_discount: Optional[Decimal] = Field(None, ge=0, le=1)
    per_km: Optional[Decimal] = Field(None, ge=0)


class HybridConfigResponse(HybridConfigBase):
    """Schema for hybrid configuration response"""
    id: int
    billing_model_id: int
    created_at: datetime
    updated_at: datetime
    
    model_config = ConfigDict(from_attributes=True)


class HybridCalculationRequest(BaseModel):
    """Request schema for hybrid cost calculation"""
    trips: int = Field(..., ge=0, description="Number of trips")
    distance: int = Field(default=0, ge=0, description="Total distance in km")
    
    # Hybrid config (if simulating without existing model)
    hybrid_config: Optional[HybridConfigCreate] = None


class HybridCalculationResponse(BaseModel):
    """Response schema for hybrid cost calculation"""
    total_cost: Decimal = Field(..., description="Total calculated cost")
    base_package_cost: Decimal = Field(..., description="Base package cost")
    additional_trips_cost: Decimal = Field(..., description="Cost for additional trips")
    km_cost: Decimal = Field(..., description="Distance-based cost")
    hybrid_discount_applied: Decimal = Field(..., description="Hybrid discount applied")
    bulk_discount_applied: Decimal = Field(..., description="Bulk discount applied")
    
    # Breakdown details
    breakdown: dict = Field(..., description="Detailed calculation breakdown")
    
    # Summary
    total_trips: int
    included_trips: int
    additional_trips: int
    model_used: str = Field(..., description="Which model was applied (package/trip/hybrid)")
