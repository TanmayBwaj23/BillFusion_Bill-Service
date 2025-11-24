"""
Common Billing Schemas - Shared models and enums
"""
from pydantic import BaseModel, Field, ConfigDict
from typing import Optional, Dict, Any, List
from datetime import datetime
from decimal import Decimal
from enum import Enum


class BillingModelTypeEnum(str, Enum):
    """Billing model types"""
    PACKAGE = "package"
    TRIP = "trip"
    HYBRID = "hybrid"


class BillingSuggestionStatusEnum(str, Enum):
    """Billing suggestion status"""
    PENDING = "pending"
    UNDER_REVIEW = "under_review"
    APPROVED = "approved"
    REJECTED = "rejected"


class PayoutStatusEnum(str, Enum):
    """Payout status"""
    PENDING = "pending"
    PROCESSING = "processing"
    PAID = "paid"
    FAILED = "failed"


# ========== Billing Model ==========

class BillingModelBase(BaseModel):
    """Base schema for billing model"""
    contract_id: Optional[str] = Field(None, max_length=100)
    effective_date: datetime
    expiry_date: Optional[datetime] = None
    renewal_terms: Optional[str] = None


class BillingModelCreate(BillingModelBase):
    """Schema for creating billing model"""
    vendor_id: int = Field(..., gt=0)
    model_type: BillingModelTypeEnum


class BillingModelResponse(BillingModelBase):
    """Schema for billing model response"""
    id: int
    vendor_id: int
    model_type: BillingModelTypeEnum
    is_active: bool
    is_default: bool
    created_at: datetime
    updated_at: datetime
    
    model_config = ConfigDict(from_attributes=True)


# ========== Incentive Rules ==========

class IncentiveRuleBase(BaseModel):
    """Base schema for incentive rule"""
    rule_name: str = Field(..., max_length=100)
    rule_type: str = Field(..., max_length=50)
    parameters: Dict[str, Any] = Field(..., description="Rule parameters as JSON")
    description: Optional[str] = None
    is_active: bool = True


class IncentiveRuleCreate(IncentiveRuleBase):
    """Schema for creating incentive rule"""
    pass


class IncentiveRuleResponse(IncentiveRuleBase):
    """Schema for incentive rule response"""
    id: int
    billing_model_id: int
    created_at: datetime
    updated_at: datetime
    
    model_config = ConfigDict(from_attributes=True)


# ========== Surge Rules ==========

class SurgeRuleBase(BaseModel):
    """Base schema for surge rule"""
    rule_name: str = Field(..., max_length=100)
    rule_type: str = Field(..., max_length=50)
    multiplier: Decimal = Field(..., ge=1.0, le=10.0)
    conditions: Dict[str, Any] = Field(..., description="Surge conditions as JSON")
    priority: int = Field(default=0, ge=0)
    is_active: bool = True


class SurgeRuleCreate(SurgeRuleBase):
    """Schema for creating surge rule"""
    pass


class SurgeRuleResponse(SurgeRuleBase):
    """Schema for surge rule response"""
    id: int
    billing_model_id: int
    created_at: datetime
    updated_at: datetime
    
    model_config = ConfigDict(from_attributes=True)


# ========== Penalties ==========

class PenaltyBase(BaseModel):
    """Base schema for penalty"""
    penalty_type: str = Field(..., max_length=50)
    penalty_name: str = Field(..., max_length=100)
    amount: Decimal = Field(..., ge=0)
    threshold: int = Field(default=0, ge=0)
    threshold_unit: Optional[str] = Field(None, max_length=20)
    description: Optional[str] = None
    is_active: bool = True


class PenaltyCreate(PenaltyBase):
    """Schema for creating penalty"""
    pass


class PenaltyResponse(PenaltyBase):
    """Schema for penalty response"""
    id: int
    billing_model_id: int
    created_at: datetime
    updated_at: datetime
    
    model_config = ConfigDict(from_attributes=True)


# ========== Billing Caps ==========

class BillingCapBase(BaseModel):
    """Base schema for billing caps"""
    max_trips_per_day: int = Field(default=0, ge=0)
    max_km_per_trip: int = Field(default=0, ge=0)
    max_hours_per_trip: int = Field(default=0, ge=0)
    vehicle_capacity_limit: int = Field(default=0, ge=0)


class BillingCapCreate(BillingCapBase):
    """Schema for creating billing cap"""
    pass


class BillingCapResponse(BillingCapBase):
    """Schema for billing cap response"""
    id: int
    billing_model_id: int
    created_at: datetime
    updated_at: datetime
    
    model_config = ConfigDict(from_attributes=True)


# ========== Billing Suggestions ==========

class BillingSuggestionBase(BaseModel):
    """Base schema for billing suggestion"""
    suggestion_type: str = Field(..., max_length=50)
    category: str = Field(..., max_length=50)
    title: str = Field(..., max_length=200)
    current_value: str = Field(..., max_length=100)
    suggested_value: str = Field(..., max_length=100)
    reason: str
    business_justification: Optional[str] = None
    expected_impact: Optional[str] = Field(None, max_length=200)


class BillingSuggestionCreate(BillingSuggestionBase):
    """Schema for creating billing suggestion"""
    billing_model_id: int


class BillingSuggestionUpdate(BaseModel):
    """Schema for updating billing suggestion"""
    status: BillingSuggestionStatusEnum
    rejection_reason: Optional[str] = None


class BillingSuggestionResponse(BillingSuggestionBase):
    """Schema for billing suggestion response"""
    id: int
    billing_model_id: int
    vendor_id: int
    status: BillingSuggestionStatusEnum
    reviewed_by: Optional[int]
    reviewed_at: Optional[datetime]
    rejection_reason: Optional[str]
    submitted_at: datetime
    created_at: datetime
    updated_at: datetime
    
    model_config = ConfigDict(from_attributes=True)


# ========== Payout History ==========

class PayoutHistoryBase(BaseModel):
    """Base schema for payout history"""
    billing_month: str = Field(..., pattern=r'^\d{4}-\d{2}$')
    billing_start_date: datetime
    billing_end_date: datetime


class PayoutHistoryResponse(PayoutHistoryBase):
    """Schema for payout history response"""
    id: int
    billing_model_id: int
    vendor_id: int
    total_payout: Decimal
    base_amount: Decimal
    incentives: Decimal
    extra_charges: Decimal
    penalties_deducted: Decimal
    trips_count: int
    total_km: int
    total_hours: Decimal
    breakdown: Optional[Dict[str, Any]]
    payout_status: PayoutStatusEnum
    payment_method: Optional[str]
    payment_reference: Optional[str]
    paid_date: Optional[datetime]
    generated_at: datetime
    created_at: datetime
    updated_at: datetime
    
    model_config = ConfigDict(from_attributes=True)


# ========== Complete Billing Configuration ==========

class CompleteBillingConfigResponse(BaseModel):
    """Complete billing configuration with all details"""
    billing_model: BillingModelResponse
    package_config: Optional[Dict[str, Any]] = None
    trip_config: Optional[Dict[str, Any]] = None
    hybrid_config: Optional[Dict[str, Any]] = None
    incentive_rules: List[IncentiveRuleResponse] = []
    surge_rules: List[SurgeRuleResponse] = []
    penalties: List[PenaltyResponse] = []
    caps: Optional[BillingCapResponse] = None
    
    model_config = ConfigDict(from_attributes=True)
