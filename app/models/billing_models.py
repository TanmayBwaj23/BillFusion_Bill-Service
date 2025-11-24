"""
Billing Models - Database models for billing configurations
Supports Package, Trip, and Hybrid billing models with comprehensive features
"""
from sqlalchemy import (
    Column, Integer, String, Numeric, Boolean, DateTime, ForeignKey,
    Enum as SQLEnum, Text, JSON, Index
)
from sqlalchemy.orm import relationship
from sqlalchemy.sql import func
from datetime import datetime
from enum import Enum
from app.core.database import Base


class BillingModelType(str, Enum):
    """Billing model types"""
    PACKAGE = "package"
    TRIP = "trip"
    HYBRID = "hybrid"


class BillingSuggestionStatus(str, Enum):
    """Billing suggestion status"""
    PENDING = "pending"
    UNDER_REVIEW = "under_review"
    APPROVED = "approved"
    REJECTED = "rejected"


class PayoutStatus(str, Enum):
    """Payout status"""
    PENDING = "pending"
    PROCESSING = "processing"
    PAID = "paid"
    FAILED = "failed"


class BillingModel(Base):
    """
    Main billing model - links vendor to their billing configuration
    """
    __tablename__ = "billing_models"
    
    id = Column(Integer, primary_key=True, index=True)
    vendor_id = Column(Integer, nullable=False, index=True)  # FK to auth-service users table
    model_type = Column(SQLEnum(BillingModelType), nullable=False)
    
    # Contract information
    contract_id = Column(String(100), unique=True, index=True)
    effective_date = Column(DateTime, nullable=False)
    expiry_date = Column(DateTime)
    renewal_terms = Column(Text)
    
    # Status
    is_active = Column(Boolean, default=True, index=True)
    is_default = Column(Boolean, default=False)
    
    # Timestamps
    created_at = Column(DateTime, server_default=func.now(), nullable=False)
    updated_at = Column(DateTime, server_default=func.now(), onupdate=func.now(), nullable=False)
    created_by = Column(Integer)  # User ID who created
    updated_by = Column(Integer)  # User ID who last updated
    
    # Relationships
    package_config = relationship("PackageConfig", back_populates="billing_model", uselist=False, cascade="all, delete-orphan")
    trip_config = relationship("TripConfig", back_populates="billing_model", uselist=False, cascade="all, delete-orphan")
    hybrid_config = relationship("HybridConfig", back_populates="billing_model", uselist=False, cascade="all, delete-orphan")
    incentive_rules = relationship("IncentiveRule", back_populates="billing_model", cascade="all, delete-orphan")
    surge_rules = relationship("SurgeRule", back_populates="billing_model", cascade="all, delete-orphan")
    penalties = relationship("Penalty", back_populates="billing_model", cascade="all, delete-orphan")
    caps = relationship("BillingCap", back_populates="billing_model", uselist=False, cascade="all, delete-orphan")
    suggestions = relationship("BillingSuggestion", back_populates="billing_model", cascade="all, delete-orphan")
    payouts = relationship("PayoutHistory", back_populates="billing_model", cascade="all, delete-orphan")
    
    __table_args__ = (
        Index('idx_vendor_active', 'vendor_id', 'is_active'),
    )


class PackageConfig(Base):
    """Package Model Configuration"""
    __tablename__ = "package_configs"
    
    id = Column(Integer, primary_key=True, index=True)
    billing_model_id = Column(Integer, ForeignKey("billing_models.id"), unique=True, nullable=False)
    
    # Base package details
    monthly_fixed = Column(Numeric(12, 2), nullable=False)  # Base monthly cost
    included_trips = Column(Integer, nullable=False)  # Trips included in package
    included_km = Column(Integer, nullable=False)  # KM included in package
    
    # Overage rates
    overage_per_trip = Column(Numeric(10, 2), nullable=False)  # Rate for extra trips
    overage_per_km = Column(Numeric(10, 2), nullable=False)  # Rate for extra km
    
    # Multipliers
    peak_hour_multiplier = Column(Numeric(5, 2), default=1.0)  # Peak hour multiplier
    weekend_multiplier = Column(Numeric(5, 2), default=1.0)  # Weekend multiplier
    night_shift_bonus = Column(Numeric(10, 2), default=0.0)  # Night shift flat bonus
    holiday_multiplier = Column(Numeric(5, 2), default=1.0)  # Holiday multiplier
    
    # Timestamps
    created_at = Column(DateTime, server_default=func.now(), nullable=False)
    updated_at = Column(DateTime, server_default=func.now(), onupdate=func.now(), nullable=False)
    
    # Relationship
    billing_model = relationship("BillingModel", back_populates="package_config")


class TripConfig(Base):
    """Trip Model Configuration"""
    __tablename__ = "trip_configs"
    
    id = Column(Integer, primary_key=True, index=True)
    billing_model_id = Column(Integer, ForeignKey("billing_models.id"), unique=True, nullable=False)
    
    # Base rates
    per_trip = Column(Numeric(10, 2), nullable=False)  # Base rate per trip
    per_km = Column(Numeric(10, 2), nullable=False)  # Base rate per km
    per_hour = Column(Numeric(10, 2), default=0.0)  # Rate per hour (optional)
    minimum_fare = Column(Numeric(10, 2), default=0.0)  # Minimum fare per trip
    
    # Multipliers
    peak_hour_multiplier = Column(Numeric(5, 2), default=1.0)
    weekend_multiplier = Column(Numeric(5, 2), default=1.0)
    
    # Additional charges
    waiting_charges = Column(Numeric(10, 2), default=0.0)  # Per minute waiting
    cancellation_fee = Column(Numeric(10, 2), default=0.0)
    
    # Timestamps
    created_at = Column(DateTime, server_default=func.now(), nullable=False)
    updated_at = Column(DateTime, server_default=func.now(), onupdate=func.now(), nullable=False)
    
    # Relationship
    billing_model = relationship("BillingModel", back_populates="trip_config")


class HybridConfig(Base):
    """Hybrid Model Configuration - Combination of Package and Trip"""
    __tablename__ = "hybrid_configs"
    
    id = Column(Integer, primary_key=True, index=True)
    billing_model_id = Column(Integer, ForeignKey("billing_models.id"), unique=True, nullable=False)
    
    # Base package component
    base_package = Column(Numeric(12, 2), nullable=False)  # Base package cost
    included_trips = Column(Integer, nullable=False)  # Trips included in base
    
    # Additional trip rates
    additional_per_trip = Column(Numeric(10, 2), nullable=False)  # Rate beyond included trips
    
    # Hybrid logic
    switch_threshold = Column(Integer, default=0)  # Trips after which trip model applies
    hybrid_discount = Column(Numeric(5, 4), default=0.0)  # Discount on overage (0-1, e.g., 0.15 = 15%)
    bulk_trip_discount = Column(Numeric(5, 4), default=0.0)  # Discount for bulk trips
    
    # Optional per-km component
    per_km = Column(Numeric(10, 2), default=0.0)  # Optional per-km rate
    
    # Timestamps
    created_at = Column(DateTime, server_default=func.now(), nullable=False)
    updated_at = Column(DateTime, server_default=func.now(), onupdate=func.now(), nullable=False)
    
    # Relationship
    billing_model = relationship("BillingModel", back_populates="hybrid_config")


class IncentiveRule(Base):
    """Incentive rules for bonuses and extra compensation"""
    __tablename__ = "incentive_rules"
    
    id = Column(Integer, primary_key=True, index=True)
    billing_model_id = Column(Integer, ForeignKey("billing_models.id"), nullable=False)
    
    rule_name = Column(String(100), nullable=False)  # e.g., "Extra Hours", "Performance Bonus"
    rule_type = Column(String(50), nullable=False)  # e.g., "extra_hours", "extra_km", "performance", "loyalty"
    
    # Rule parameters (stored as JSON for flexibility)
    # Example: {"threshold": 10, "rate": 75} for extra hours
    # Example: {"target": 95, "amount": 5000} for performance bonus
    parameters = Column(JSON, nullable=False)
    
    description = Column(Text)
    is_active = Column(Boolean, default=True)
    
    # Timestamps
    created_at = Column(DateTime, server_default=func.now(), nullable=False)
    updated_at = Column(DateTime, server_default=func.now(), onupdate=func.now(), nullable=False)
    
    # Relationship
    billing_model = relationship("BillingModel", back_populates="incentive_rules")


class SurgeRule(Base):
    """Surge pricing rules for dynamic pricing"""
    __tablename__ = "surge_rules"
    
    id = Column(Integer, primary_key=True, index=True)
    billing_model_id = Column(Integer, ForeignKey("billing_models.id"), nullable=False)
    
    rule_name = Column(String(100), nullable=False)  # e.g., "Peak Hour Surge", "Demand Surge"
    rule_type = Column(String(50), nullable=False)  # e.g., "time_based", "demand_based", "holiday"
    
    # Surge multiplier
    multiplier = Column(Numeric(5, 2), nullable=False)
    
    # Conditions (stored as JSON for flexibility)
    # Example: {"days": [1,2,3,4,5], "hours": [8,9,10,17,18,19]} for peak hours
    # Example: {"demand_threshold": 0.8, "area": "downtown"} for demand-based
    conditions = Column(JSON, nullable=False)
    
    priority = Column(Integer, default=0)  # Higher priority rules apply first
    is_active = Column(Boolean, default=True)
    
    # Timestamps
    created_at = Column(DateTime, server_default=func.now(), nullable=False)
    updated_at = Column(DateTime, server_default=func.now(), onupdate=func.now(), nullable=False)
    
    # Relationship
    billing_model = relationship("BillingModel", back_populates="surge_rules")


class Penalty(Base):
    """Penalty structure for service violations"""
    __tablename__ = "penalties"
    
    id = Column(Integer, primary_key=True, index=True)
    billing_model_id = Column(Integer, ForeignKey("billing_models.id"), nullable=False)
    
    penalty_type = Column(String(50), nullable=False)  # e.g., "late_pickup", "cancellation", "no_show"
    penalty_name = Column(String(100), nullable=False)
    
    # Penalty amount or percentage
    amount = Column(Numeric(10, 2), default=0.0)
    
    # Threshold (if applicable)
    # Example: 15 minutes for late pickup
    threshold = Column(Integer, default=0)
    threshold_unit = Column(String(20))  # e.g., "minutes", "hours", "count"
    
    description = Column(Text)
    is_active = Column(Boolean, default=True)
    
    # Timestamps
    created_at = Column(DateTime, server_default=func.now(), nullable=False)
    updated_at = Column(DateTime, server_default=func.now(), onupdate=func.now(), nullable=False)
    
    # Relationship
    billing_model = relationship("BillingModel", back_populates="penalties")


class BillingCap(Base):
    """Vehicle and operational limits/caps"""
    __tablename__ = "billing_caps"
    
    id = Column(Integer, primary_key=True, index=True)
    billing_model_id = Column(Integer, ForeignKey("billing_models.id"), unique=True, nullable=False)
    
    # Caps
    max_trips_per_day = Column(Integer, default=0)
    max_km_per_trip = Column(Integer, default=0)
    max_hours_per_trip = Column(Integer, default=0)
    vehicle_capacity_limit = Column(Integer, default=0)
    
    # Timestamps
    created_at = Column(DateTime, server_default=func.now(), nullable=False)
    updated_at = Column(DateTime, server_default=func.now(), onupdate=func.now(), nullable=False)
    
    # Relationship
    billing_model = relationship("BillingModel", back_populates="caps")


class BillingSuggestion(Base):
    """Vendor suggestions for billing model changes"""
    __tablename__ = "billing_suggestions"
    
    id = Column(Integer, primary_key=True, index=True)
    billing_model_id = Column(Integer, ForeignKey("billing_models.id"), nullable=False)
    vendor_id = Column(Integer, nullable=False, index=True)
    
    # Suggestion details
    suggestion_type = Column(String(50), nullable=False)  # e.g., "rate_adjustment", "limit_adjustment"
    category = Column(String(50), nullable=False)  # e.g., "rates", "limits", "incentives"
    title = Column(String(200), nullable=False)
    
    # Values
    current_value = Column(String(100), nullable=False)
    suggested_value = Column(String(100), nullable=False)
    
    # Justification
    reason = Column(Text, nullable=False)
    business_justification = Column(Text)
    expected_impact = Column(String(200))
    
    # Status and review
    status = Column(SQLEnum(BillingSuggestionStatus), default=BillingSuggestionStatus.PENDING, index=True)
    reviewed_by = Column(Integer)  # Admin user ID
    reviewed_at = Column(DateTime)
    rejection_reason = Column(Text)
    
    # Timestamps
    submitted_at = Column(DateTime, server_default=func.now(), nullable=False)
    created_at = Column(DateTime, server_default=func.now(), nullable=False)
    updated_at = Column(DateTime, server_default=func.now(), onupdate=func.now(), nullable=False)
    
    # Relationship
    billing_model = relationship("BillingModel", back_populates="suggestions")
    
    __table_args__ = (
        Index('idx_vendor_status', 'vendor_id', 'status'),
    )


class PayoutHistory(Base):
    """Historical payout records"""
    __tablename__ = "payout_history"
    
    id = Column(Integer, primary_key=True, index=True)
    billing_model_id = Column(Integer, ForeignKey("billing_models.id"), nullable=False)
    vendor_id = Column(Integer, nullable=False, index=True)
    
    # Billing period
    billing_month = Column(String(7), nullable=False)  # Format: YYYY-MM
    billing_start_date = Column(DateTime, nullable=False)
    billing_end_date = Column(DateTime, nullable=False)
    
    # Payout amounts
    total_payout = Column(Numeric(15, 2), nullable=False)
    base_amount = Column(Numeric(15, 2), nullable=False)
    incentives = Column(Numeric(15, 2), default=0.0)
    extra_charges = Column(Numeric(15, 2), default=0.0)
    penalties_deducted = Column(Numeric(15, 2), default=0.0)
    
    # Trip information
    trips_count = Column(Integer, default=0)
    total_km = Column(Integer, default=0)
    total_hours = Column(Numeric(10, 2), default=0.0)
    
    # Detailed breakdown (JSON)
    breakdown = Column(JSON)  # Detailed calculation breakdown
    
    # Payout status
    payout_status = Column(SQLEnum(PayoutStatus), default=PayoutStatus.PENDING, index=True)
    payment_method = Column(String(50))
    payment_reference = Column(String(100))
    paid_date = Column(DateTime)
    
    # Timestamps
    generated_at = Column(DateTime, server_default=func.now(), nullable=False)
    created_at = Column(DateTime, server_default=func.now(), nullable=False)
    updated_at = Column(DateTime, server_default=func.now(), onupdate=func.now(), nullable=False)
    
    # Relationship
    billing_model = relationship("BillingModel", back_populates="payouts")
    
    __table_args__ = (
        Index('idx_vendor_month', 'vendor_id', 'billing_month'),
        Index('idx_status_month', 'payout_status', 'billing_month'),
    )
