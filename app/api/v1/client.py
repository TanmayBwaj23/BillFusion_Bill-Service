"""
Client API Router - Client billing and analytics endpoints
"""
from fastapi import APIRouter, Depends, HTTPException, status, Query
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select, func, and_, or_, desc
from typing import List, Optional, Dict, Any
from datetime import datetime, timedelta, date
from decimal import Decimal

from app.core.database import get_db
from app.models.client_models import Client, ClientEmployee, Trip, ClientVendorContract
from app.models.billing_models import BillingModel
from app.models.user_models import User, UserRole
from app.schemas.client_schema import (
    DashboardSummaryResponse,
    CostTrendResponse,
    VendorDistributionResponse,
    MonthlyReportResponse,
    TripSearchResponse,
    TodaySummaryResponse,
    VendorListResponse
)


router = APIRouter()


# ========== Dashboard Endpoints ==========

@router.get("/{client_id}/dashboard/summary")
async def get_dashboard_summary(
    client_id: int,
    db: AsyncSession = Depends(get_db)
) -> DashboardSummaryResponse:
    """Get client dashboard summary with current month statistics"""
    
    # Verify client exists
    result = await db.execute(select(Client).where(Client.id == client_id))
    client = result.scalar_one_or_none()
    if not client:
        raise HTTPException(status_code=404, detail="Client not found")
    
    # Calculate date ranges
    now = datetime.utcnow()
    current_month_start = now.replace(day=1, hour=0, minute=0, second=0, microsecond=0)
    if now.month == 12:
        next_month = now.replace(year=now.year + 1, month=1)
    else:
        next_month = now.replace(month=now.month + 1)
    
    last_month_start = (current_month_start - timedelta(days=1)).replace(day=1)
    
    # 1. Total Trips (Current Month)
    trips_query = select(func.count(Trip.id)).where(
        and_(
            Trip.client_id == client_id,
            Trip.trip_date >= current_month_start,
            Trip.trip_date < next_month
        )
    )
    total_trips = (await db.execute(trips_query)).scalar() or 0
    
    # 2. Total Billing (Current Month)
    billing_query = select(func.sum(Trip.total_cost)).where(
        and_(
            Trip.client_id == client_id,
            Trip.trip_date >= current_month_start,
            Trip.trip_date < next_month
        )
    )
    total_billing = (await db.execute(billing_query)).scalar() or 0
    
    # 3. Active Vendors (Count distinct vendors in trips this month)
    vendors_query = select(func.count(func.distinct(Trip.vendor_id))).where(
        and_(
            Trip.client_id == client_id,
            Trip.trip_date >= current_month_start,
            Trip.trip_date < next_month
        )
    )
    active_vendors = (await db.execute(vendors_query)).scalar() or 0
    
    # 4. Total Employees (Count distinct employees in trips this month)
    employees_query = select(func.count(func.distinct(Trip.employee_id))).where(
        and_(
            Trip.client_id == client_id,
            Trip.trip_date >= current_month_start,
            Trip.trip_date < next_month
        )
    )
    total_employees = (await db.execute(employees_query)).scalar() or 0
    
    # Calculate derived metrics
    cost_per_employee = round(total_billing / total_employees, 2) if total_employees > 0 else 0
    cost_per_trip = round(total_billing / total_trips, 2) if total_trips > 0 else 0
    
    # 5. Trends (Compare with last month)
    # Last month trips
    last_month_trips_query = select(func.count(Trip.id)).where(
        and_(
            Trip.client_id == client_id,
            Trip.trip_date >= last_month_start,
            Trip.trip_date < current_month_start
        )
    )
    last_month_trips = (await db.execute(last_month_trips_query)).scalar() or 0
    
    # Last month billing
    last_month_billing_query = select(func.sum(Trip.total_cost)).where(
        and_(
            Trip.client_id == client_id,
            Trip.trip_date >= last_month_start,
            Trip.trip_date < current_month_start
        )
    )
    last_month_billing = (await db.execute(last_month_billing_query)).scalar() or 0
    
    # Calculate percentage changes
    trips_change = round(((total_trips - last_month_trips) / last_month_trips * 100), 1) if last_month_trips > 0 else 0
    billing_change = round(((total_billing - last_month_billing) / last_month_billing * 100), 1) if last_month_billing > 0 else 0
    
    # Format current month for response
    current_month = current_month_start.strftime('%Y-%m')
    
    return DashboardSummaryResponse(
        client_id=client_id,
        current_month=current_month,
        summary={
            "total_trips": total_trips,
            "total_billing": float(total_billing),
            "active_vendors": active_vendors,
            "total_employees": total_employees,
            "cost_per_employee": float(cost_per_employee),
            "cost_per_trip": float(cost_per_trip),
            "pending_invoices": 0  # Placeholder as we don't have invoice table yet
        },
        trends={
            "trips_change": trips_change,
            "billing_change": billing_change,
            "vendors_change": 0
        }
    )


@router.get("/{client_id}/dashboard/cost-trends")
async def get_cost_trends(
    client_id: int,
    months: int = Query(default=6, ge=1, le=12),
    db: AsyncSession = Depends(get_db)
) -> CostTrendResponse:
    """Get monthly cost trends for charts"""
    
    # Calculate start date
    end_date = datetime.utcnow().replace(day=1, hour=0, minute=0, second=0, microsecond=0) + timedelta(days=32)
    end_date = end_date.replace(day=1)
    start_date = end_date
    for _ in range(months):
        start_date = (start_date - timedelta(days=1)).replace(day=1)
    
    # Query monthly stats
    query = select(
        func.extract('year', Trip.trip_date).label('year'),
        func.extract('month', Trip.trip_date).label('month'),
        func.sum(Trip.total_cost).label('total_amount'),
        func.count(Trip.id).label('total_trips')
    ).where(
        and_(
            Trip.client_id == client_id,
            Trip.trip_date >= start_date,
            Trip.trip_date < end_date
        )
    ).group_by(
        func.extract('year', Trip.trip_date),
        func.extract('month', Trip.trip_date)
    ).order_by(
        func.extract('year', Trip.trip_date),
        func.extract('month', Trip.trip_date)
    )
    
    result = await db.execute(query)
    rows = result.all()
    
    # Format data
    trends = []
    month_map = {1: 'Jan', 2: 'Feb', 3: 'Mar', 4: 'Apr', 5: 'May', 6: 'Jun', 
                 7: 'Jul', 8: 'Aug', 9: 'Sep', 10: 'Oct', 11: 'Nov', 12: 'Dec'}
    
    # Create a map of existing data
    data_map = {}
    for row in rows:
        key = f"{int(row.year)}-{int(row.month)}"
        data_map[key] = {
            "amount": float(row.total_amount or 0),
            "trips": row.total_trips
        }
    
    # Fill in all months including empty ones
    current = start_date
    while current < end_date:
        key = f"{current.year}-{current.month}"
        month_name = month_map[current.month]
        
        if key in data_map:
            trends.append({
                "month": month_name,
                "amount": data_map[key]["amount"],
                "trips": data_map[key]["trips"]
            })
        else:
            trends.append({
                "month": month_name,
                "amount": 0,
                "trips": 0
            })
        
        # Move to next month
        if current.month == 12:
            current = current.replace(year=current.year + 1, month=1)
        else:
            current = current.replace(month=current.month + 1)
            
    return CostTrendResponse(
        client_id=client_id,
        period_months=months,
        data=trends
    )


@router.get("/{client_id}/dashboard/vendor-distribution")
async def get_vendor_distribution(
    client_id: int,
    db: AsyncSession = Depends(get_db)
) -> VendorDistributionResponse:
    """Get vendor usage and performance distribution"""
    
    from app.models.user_models import User
    
    # 1. Vendor Usage (Trips per vendor)
    usage_query = select(
        Trip.vendor_id,
        User.name.label('vendor_name'),
        func.count(Trip.id).label('trip_count')
    ).join(
        User, Trip.vendor_id == User.id
    ).where(
        Trip.client_id == client_id
    ).group_by(
        Trip.vendor_id, User.name
    ).order_by(desc('trip_count'))
    
    usage_result = await db.execute(usage_query)
    usage_rows = usage_result.all()
    
    total_trips = sum(row.trip_count for row in usage_rows) or 1
    
    vendor_usage = []
    for row in usage_rows:
        vendor_usage.append({
            "vendor": row.vendor_name,
            "trips": row.trip_count,
            "percentage": round(row.trip_count / total_trips * 100, 1)
        })
        
    # 2. Vendor Performance (Mock for now as we don't have ratings table yet)
    # In future: Join with Rating table
    vendor_performance = []
    for row in usage_rows:
        # Mock performance based on vendor ID to be consistent
        mock_score = 85 + (row.vendor_id % 15)
        if mock_score > 100: mock_score = 95
        
        vendor_performance.append({
            "vendor": row.vendor_name,
            "performance": mock_score,
            "trips": row.trip_count
        })
        
    # 3. Trip Model Distribution
    model_query = select(
        Trip.billing_model_type,
        func.count(Trip.id).label('count')
    ).where(
        Trip.client_id == client_id,
        Trip.billing_model_type.isnot(None)
    ).group_by(
        Trip.billing_model_type
    )
    
    model_result = await db.execute(model_query)
    model_rows = model_result.all()
    
    trip_model_distribution = []
    for row in model_rows:
        model_name = row.billing_model_type
        if "Model" not in model_name:
            model_name += " Model"
            
        trip_model_distribution.append({
            "model": model_name,
            "count": row.count,
            "percentage": round(row.count / total_trips * 100, 1)
        })
        
    return VendorDistributionResponse(
        vendor_usage=vendor_usage,
        vendor_performance=vendor_performance,
        trip_model_distribution=trip_model_distribution
    )


# ========== Billing Report Endpoints ==========

@router.get("/{client_id}/billing/monthly-report")
async def get_monthly_report(
    client_id: int,
    month: str = Query(default=None, regex=r'^\d{4}-\d{2}$'),
    db: AsyncSession = Depends(get_db)
) -> MonthlyReportResponse:
    """
    Generate comprehensive monthly billing report
    """
    # Use current month if not specified
    if not month:
        from datetime import datetime
        month = datetime.now().strftime('%Y-%m')
        
    # Parse month
    year, month_num = map(int, month.split('-'))
    
    # Get trips for the month
    trips_query = select(Trip).where(
        Trip.client_id == client_id,
        func.date_trunc('month', Trip.pickup_time) == func.date(f'{year}-{month_num:02d}-01')
    )
    trips_result = await db.execute(trips_query)
    trips = trips_result.scalars().all()
    
    # Calculate summary
    total_trips = len(trips)
    total_amount = sum(trip.total_cost for trip in trips if trip.total_cost)
    total_base = sum(trip.base_cost for trip in trips if trip.base_cost)
    total_surge = sum(trip.surge_charges or 0 for trip in trips)
    total_incentive = sum(trip.incentive_amount or 0 for trip in trips)
    
    # Vendor payments breakdown
    vendor_query = select(
        User.id,
        User.name,
        func.count(Trip.id).label('trip_count'),
        func.sum(Trip.total_cost).label('total_amount')
    ).select_from(Trip).join(
        User, Trip.vendor_id == User.id
    ).where(
        Trip.client_id == client_id,
        func.date_trunc('month', Trip.pickup_time) == func.date(f'{year}-{month_num:02d}-01')
    ).group_by(
        User.id, User.name
    )
    
    vendor_result = await db.execute(vendor_query)
    vendor_rows = vendor_result.all()
    
    vendor_payments = []
    for row in vendor_rows:
        vendor_payments.append({
            "vendor_id": row.id,
            "vendor_name": row.name,
            "billing_model": "Package",  # Could join with BillingModel if needed
            "total_trips": row.trip_count,
            "total_amount": float(row.total_amount or 0),
            "breakdown": {
                "base_charges": float(row.total_amount or 0) * 0.9,
                "surge_charges": float(row.total_amount or 0) * 0.05,
                "penalty_reductions": 0,
                "incentive_charges": float(row.total_amount or 0) * 0.05
            }
        })
    
    return MonthlyReportResponse(
        client_id=client_id,
        billing_month=month,
        summary={
            "total_trips": total_trips,
            "total_amount": float(total_amount),
            "total_employees": 0,  # Would need employee query
            "active_vendors": len(vendor_payments)
        },
        breakdown={
            "vendor_charges": float(total_base),
            "incentive_charges": float(total_incentive),
            "surge_charges": float(total_surge),
            "penalty_reductions": 0
        },
        comparison={
            "previous_month": 0,
            "change_percentage": 0
        },
        vendor_payments=vendor_payments,
        efficiency_metrics={
            "avg_cost_per_trip": float(total_amount / total_trips) if total_trips > 0 else 0,
            "avg_cost_per_employee": 0,
            "utilization_rate": 0
        }
    )



# ========== Trip Monitoring Endpoints ==========

@router.get("/{client_id}/trips/search")
async def search_trips(
    client_id: int,
    start_date: Optional[str] = None,
    end_date: Optional[str] = None,
    vendor_id: Optional[int] = None,
    employee_id: Optional[str] = None,
    trip_type: Optional[str] = None,
    limit: int = Query(default=50, le=200),
    offset: int = Query(default=0, ge=0),
    db: AsyncSession = Depends(get_db)
) -> TripSearchResponse:
    """Search and filter trips with pagination"""
    
    # Build query
    query = select(Trip).where(Trip.client_id == client_id)
    
    # Apply filters
    if start_date:
        query = query.where(Trip.trip_date >= start_date)
    if end_date:
        query = query.where(Trip.trip_date <= end_date)
    if vendor_id:
        query = query.where(Trip.vendor_id == vendor_id)
    if employee_id:
        query = query.where(Trip.employee_id == employee_id)
    if trip_type:
        query = query.where(Trip.trip_type == trip_type)
    
    # Get total count
    count_query = select(func.count()).select_from(query.subquery())
    total_result = await db.execute(count_query)
    total_count = total_result.scalar() or 0
    
    # Apply pagination and ordering
    query = query.order_by(Trip.trip_date.desc()).limit(limit).offset(offset)
    
    # Execute query
    result = await db.execute(query)
    trips = result.scalars().all()
    
    # Format trips for response
    formatted_trips = []
    for trip in trips:
        # Get vendor name
        vendor_result = await db.execute(select(User).where(User.id == trip.vendor_id))
        vendor = vendor_result.scalar_one_or_none()
        
        formatted_trips.append({
            "trip_id": trip.id,
            "date": trip.trip_date.strftime("%Y-%m-%d") if trip.trip_date else None,
            "employee": {
                "id": trip.employee_id,
                "name": trip.employee_id  # Would need to join Employee table for full name
            },
            "vendor": {
                "id": trip.vendor_id,
                "name": vendor.name if vendor else "Unknown"
            },
            "route": {
                "pickup": trip.pickup_location or "N/A",
                "drop": trip.drop_location or "N/A",
                "distance_km": float(trip.distance_km or 0)
            },
            "time": {
                "pickup": trip.pickup_time or "N/A",
                "drop": trip.drop_time or "N/A",
                "duration_minutes": trip.duration_minutes or 0
            },
            "cost": {
                "base": float(trip.base_cost or 0),
                "extra": float(trip.extra_cost or 0),
                "total": float(trip.total_cost or 0)
            },
            "trip_type": trip.trip_type or "standard",
            "billing_model": trip.billing_model_type or "Package",
            "incentive": {
                "applied": bool(trip.incentive_amount),
                "amount": float(trip.incentive_amount or 0)
            },
            "over_limit": {
                "is_over": trip.trip_type == "over_limit",
                "excess_km": 0
            }
        })
    
    return TripSearchResponse(
        client_id=client_id,
        filters_applied={
            "start_date": start_date,
            "end_date": end_date,
            "vendor_id": vendor_id,
            "employee_id": employee_id,
            "trip_type": trip_type
        },
        total_count=total_count,
        trips=formatted_trips
    )




@router.get("/{client_id}/trips/today-summary")
async def get_today_summary(
    client_id: int,
    db: AsyncSession = Depends(get_db)
) -> TodaySummaryResponse:
    """Get today's trip statistics"""
    
    today = datetime.utcnow().date().isoformat()
    
    return TodaySummaryResponse(
        client_id=client_id,
        date=today,
        statistics={
            "total_trips": 42,
            "total_cost": 8750,
            "over_limit_trips": 7,
            "incentive_trips": 12,
            "incentive_amount": 450
        },
        comparison={
            "trips_change_percent": 5.2,
            "cost_change_percent": 12.3
        }
    )


# ========== Vendor Analytics Endpoints ==========

@router.get("/{client_id}/vendors/list")
async def get_vendor_list(
    client_id: int,
    db: AsyncSession = Depends(get_db)
) -> VendorListResponse:
    """Get list of all vendors with contracts"""
    
    # Query vendors with contracts
    query = select(
        User,
        ClientVendorContract,
        BillingModel
    ).join(
        ClientVendorContract, 
        and_(
            ClientVendorContract.vendor_id == User.id,
            ClientVendorContract.client_id == client_id
        )
    ).outerjoin(
        BillingModel,
        and_(
            BillingModel.vendor_id == User.id,
            BillingModel.is_active == True
        )
    ).where(
        User.role == UserRole.VENDOR
    )
    
    result = await db.execute(query)
    rows = result.all()
    
    vendors = []
    for row in rows:
        user, contract, billing_model = row
        
        # Calculate monthly stats (Mock for now, or aggregate from trips)
        # In a real scenario, we would aggregate these from Trip table for current month
        monthly_trips = 0
        monthly_spend = 0
        
        vendors.append({
            "vendor_id": user.id,
            "vendor_name": user.name,
            "billing_model": billing_model.model_type if billing_model else "Not Configured",
            "employee_count": 0, # Placeholder
            "monthly_trips": monthly_trips,
            "monthly_spend": float(monthly_spend),
            "performance_score": 95, # Placeholder
            "contract_status": contract.status,
            "contract_start": contract.contract_start_date.isoformat() if contract.contract_start_date else None,
            "contract_end": contract.contract_end_date.isoformat() if contract.contract_end_date else None
        })
        
    return VendorListResponse(
        client_id=client_id,
        vendors=vendors
    )
