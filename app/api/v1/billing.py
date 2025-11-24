"""
Billing Management API Router
General billing operations, suggestions, and vendor configurations
"""
from fastapi import APIRouter, Depends, HTTPException, status, Query
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select, and_, or_
from sqlalchemy.orm import selectinload
from typing import List, Optional
from datetime import datetime

from app.core.database import get_db
from app.models.billing_models import (
    BillingModel,
    PackageConfig,
    TripConfig,
    HybridConfig,
    IncentiveRule,
    SurgeRule,
    Penalty,
    BillingCap,
    BillingSuggestion,
    BillingSuggestionStatus
)
from app.schemas.billing_schema import (
    BillingModelResponse,
    CompleteBillingConfigResponse,
    IncentiveRuleCreate,
    IncentiveRuleResponse,
    SurgeRuleCreate,
    SurgeRuleResponse,
    PenaltyCreate,
    PenaltyResponse,
    BillingCapCreate,
    BillingCapResponse,
    BillingSuggestionCreate,
    BillingSuggestionResponse,
    BillingSuggestionUpdate
)


router = APIRouter()


# ========== Billing Models ==========

@router.get("/models", response_model=List[BillingModelResponse])
async def list_billing_models(
    skip: int = 0,
    limit: int = 100,
    is_active: Optional[bool] = None,
    db: AsyncSession = Depends(get_db)
):
    """List all billing models with optional filtering"""
    query = select(BillingModel)
    
    if is_active is not None:
        query = query.where(BillingModel.is_active == is_active)
    
    query = query.offset(skip).limit(limit)
    result = await db.execute(query)
    models = result.scalars().all()
    
    return models


@router.get("/vendor/{vendor_id}", response_model=CompleteBillingConfigResponse)
async def get_vendor_billing_config(
    vendor_id: int,
    db: AsyncSession = Depends(get_db)
):
    """Get complete billing configuration for a vendor"""
    # Get active billing model
    result = await db.execute(
        select(BillingModel)
        .options(
            selectinload(BillingModel.package_config),
            selectinload(BillingModel.trip_config),
            selectinload(BillingModel.hybrid_config),
            selectinload(BillingModel.incentive_rules),
            selectinload(BillingModel.surge_rules),
            selectinload(BillingModel.penalties),
            selectinload(BillingModel.caps)
        )
        .where(
            BillingModel.vendor_id == vendor_id,
            BillingModel.is_active == True
        )
    )
    billing_model = result.scalar_one_or_none()
    
    if not billing_model:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="No active billing configuration found for this vendor"
        )
    
    return CompleteBillingConfigResponse(
        billing_model=billing_model,
        package_config=billing_model.package_config,
        trip_config=billing_model.trip_config,
        hybrid_config=billing_model.hybrid_config,
        incentive_rules=billing_model.incentive_rules,
        surge_rules=billing_model.surge_rules,
        penalties=billing_model.penalties,
        caps=billing_model.caps
    )


# ========== Incentive Rules ==========

@router.post("/incentives", response_model=IncentiveRuleResponse, status_code=status.HTTP_201_CREATED)
async def create_incentive_rule(
    billing_model_id: int,
    incentive: IncentiveRuleCreate,
    db: AsyncSession = Depends(get_db)
):
    """Create a new incentive rule"""
    new_incentive = IncentiveRule(
        billing_model_id=billing_model_id,
        rule_name=incentive.rule_name,
        rule_type=incentive.rule_type,
        parameters=incentive.parameters,
        description=incentive.description,
        is_active=incentive.is_active
    )
    
    db.add(new_incentive)
    await db.commit()
    await db.refresh(new_incentive)
    
    return new_incentive


@router.get("/incentives/{billing_model_id}", response_model=List[IncentiveRuleResponse])
async def get_incentive_rules(
    billing_model_id: int,
    active_only: bool = True,
    db: AsyncSession = Depends(get_db)
):
    """Get incentive rules for a billing model"""
    query = select(IncentiveRule).where(IncentiveRule.billing_model_id == billing_model_id)
    
    if active_only:
        query = query.where(IncentiveRule.is_active == True)
    
    result = await db.execute(query)
    rules = result.scalars().all()
    
    return rules


# ========== Surge Rules ==========

@router.post("/surge", response_model=SurgeRuleResponse, status_code=status.HTTP_201_CREATED)
async def create_surge_rule(
    billing_model_id: int,
    surge: SurgeRuleCreate,
    db: AsyncSession = Depends(get_db)
):
    """Create a new surge pricing rule"""
    new_surge = SurgeRule(
        billing_model_id=billing_model_id,
        rule_name=surge.rule_name,
        rule_type=surge.rule_type,
        multiplier=surge.multiplier,
        conditions=surge.conditions,
        priority=surge.priority,
        is_active=surge.is_active
    )
    
    db.add(new_surge)
    await db.commit()
    await db.refresh(new_surge)
    
    return new_surge


@router.get("/surge/{billing_model_id}", response_model=List[SurgeRuleResponse])
async def get_surge_rules(
    billing_model_id: int,
    active_only: bool = True,
    db: AsyncSession = Depends(get_db)
):
    """Get surge rules for a billing model"""
    query = select(SurgeRule).where(SurgeRule.billing_model_id == billing_model_id)
    
    if active_only:
        query = query.where(SurgeRule.is_active == True)
    
    # Order by priority descending
    query = query.order_by(SurgeRule.priority.desc())
    result = await db.execute(query)
    rules = result.scalars().all()
    
    return rules


# ========== Penalties ==========

@router.post("/penalties", response_model=PenaltyResponse, status_code=status.HTTP_201_CREATED)
async def create_penalty(
    billing_model_id: int,
    penalty: PenaltyCreate,
    db: AsyncSession = Depends(get_db)
):
    """Create a new penalty rule"""
    new_penalty = Penalty(
        billing_model_id=billing_model_id,
        penalty_type=penalty.penalty_type,
        penalty_name=penalty.penalty_name,
        amount=penalty.amount,
        threshold=penalty.threshold,
        threshold_unit=penalty.threshold_unit,
        description=penalty.description,
        is_active=penalty.is_active
    )
    
    db.add(new_penalty)
    await db.commit()
    await db.refresh(new_penalty)
    
    return new_penalty


@router.get("/penalties/{billing_model_id}", response_model=List[PenaltyResponse])
async def get_penalties(
    billing_model_id: int,
    active_only: bool = True,
    db: AsyncSession = Depends(get_db)
):
    """Get penalties for a billing model"""
    query = select(Penalty).where(Penalty.billing_model_id == billing_model_id)
    
    if active_only:
        query = query.where(Penalty.is_active == True)
    
    result = await db.execute(query)
    penalties = result.scalars().all()
    
    return penalties


# ========== Billing Caps ==========

@router.post("/caps", response_model=BillingCapResponse, status_code=status.HTTP_201_CREATED)
async def create_billing_cap(
    billing_model_id: int,
    cap: BillingCapCreate,
    db: AsyncSession = Depends(get_db)
):
    """Create billing caps"""
    new_cap = BillingCap(
        billing_model_id=billing_model_id,
        max_trips_per_day=cap.max_trips_per_day,
        max_km_per_trip=cap.max_km_per_trip,
        max_hours_per_trip=cap.max_hours_per_trip,
        vehicle_capacity_limit=cap.vehicle_capacity_limit
    )
    
    db.add(new_cap)
    await db.commit()
    await db.refresh(new_cap)
    
    return new_cap


@router.get("/caps/{billing_model_id}", response_model=BillingCapResponse)
async def get_billing_caps(
    billing_model_id: int,
    db: AsyncSession = Depends(get_db)
):
    """Get billing caps for a billing model"""
    result = await db.execute(
        select(BillingCap).where(BillingCap.billing_model_id == billing_model_id)
    )
    caps = result.scalar_one_or_none()
    
    if not caps:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Billing caps not found"
        )
    
    return caps


# ========== Billing Suggestions ==========

@router.post("/suggestions", response_model=BillingSuggestionResponse, status_code=status.HTTP_201_CREATED)
async def submit_billing_suggestion(
    vendor_id: int,
    suggestion: BillingSuggestionCreate,
    db: AsyncSession = Depends(get_db)
):
    """Submit a billing model change suggestion (vendor)"""
    new_suggestion = BillingSuggestion(
        billing_model_id=suggestion.billing_model_id,
        vendor_id=vendor_id,
        suggestion_type=suggestion.suggestion_type,
        category=suggestion.category,
        title=suggestion.title,
        current_value=suggestion.current_value,
        suggested_value=suggestion.suggested_value,
        reason=suggestion.reason,
        business_justification=suggestion.business_justification,
        expected_impact=suggestion.expected_impact,
        status=BillingSuggestionStatus.PENDING
    )
    
    db.add(new_suggestion)
    await db.commit()
    await db.refresh(new_suggestion)
    
    return new_suggestion


@router.get("/suggestions/{vendor_id}", response_model=List[BillingSuggestionResponse])
async def get_vendor_suggestions(
    vendor_id: int,
    status_filter: Optional[BillingSuggestionStatus] = None,
    skip: int = 0,
    limit: int = 100,
    db: AsyncSession = Depends(get_db)
):
    """Get billing suggestions for a vendor"""
    query = select(BillingSuggestion).where(BillingSuggestion.vendor_id == vendor_id)
    
    if status_filter:
        query = query.where(BillingSuggestion.status == status_filter)
    
    query = query.order_by(BillingSuggestion.submitted_at.desc())
    query = query.offset(skip).limit(limit)
    result = await db.execute(query)
    suggestions = result.scalars().all()
    
    return suggestions


@router.get("/suggestions/all", response_model=List[BillingSuggestionResponse])
async def get_all_suggestions(
    status_filter: Optional[BillingSuggestionStatus] = None,
    skip: int = 0,
    limit: int = 100,
    db: AsyncSession = Depends(get_db)
):
    """Get all billing suggestions (admin)"""
    query = select(BillingSuggestion)
    
    if status_filter:
        query = query.where(BillingSuggestion.status == status_filter)
    
    query = query.order_by(BillingSuggestion.submitted_at.desc())
    query = query.offset(skip).limit(limit)
    result = await db.execute(query)
    suggestions = result.scalars().all()
    
    return suggestions


@router.put("/suggestions/{suggestion_id}/approve", response_model=BillingSuggestionResponse)
async def approve_suggestion(
    suggestion_id: int,
    admin_user_id: int,
    db: AsyncSession = Depends(get_db)
):
    """Approve a billing suggestion (admin)"""
    result = await db.execute(
        select(BillingSuggestion).where(BillingSuggestion.id == suggestion_id)
    )
    suggestion = result.scalar_one_or_none()
    
    if not suggestion:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Suggestion not found"
        )
    
    suggestion.status = BillingSuggestionStatus.APPROVED
    suggestion.reviewed_by = admin_user_id
    suggestion.reviewed_at = datetime.utcnow()
    
    await db.commit()
    await db.refresh(suggestion)
    
    return suggestion


@router.put("/suggestions/{suggestion_id}/reject", response_model=BillingSuggestionResponse)
async def reject_suggestion(
    suggestion_id: int,
    admin_user_id: int,
    update: BillingSuggestionUpdate,
    db: AsyncSession = Depends(get_db)
):
    """Reject a billing suggestion with reason (admin)"""
    result = await db.execute(
        select(BillingSuggestion).where(BillingSuggestion.id == suggestion_id)
    )
    suggestion = result.scalar_one_or_none()
    
    if not suggestion:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Suggestion not found"
        )
    
    suggestion.status = BillingSuggestionStatus.REJECTED
    suggestion.reviewed_by = admin_user_id
    suggestion.reviewed_at = datetime.utcnow()
    suggestion.rejection_reason = update.rejection_reason
    
    await db.commit()
    await db.refresh(suggestion)
    
    return suggestion
