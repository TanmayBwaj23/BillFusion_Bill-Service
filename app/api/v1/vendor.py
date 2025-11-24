"""
Vendor API Endpoints
Provides vendor-specific data including dashboard, trips, vehicles, and drivers
"""
from fastapi import APIRouter, Depends, HTTPException, Query
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select, func, and_, desc, extract
from typing import List, Optional
from datetime import datetime, timedelta, date
import calendar

from app.core.database import get_db
from app.utils.auth_utils import get_current_user
from app.models.user_models import User, UserRole
from app.models.trip_models import VendorTrip
from app.models.vehicle_models import Vehicle
from app.models.driver_models import Driver
from app.schemas.vendor_schema import (
    VendorDashboardResponse,
    VendorTripResponse,
    VehicleResponse,
    DriverResponse,
    VendorReportsResponse
)

router = APIRouter(prefix="/vendor", tags=["vendor"])


@router.get("/dashboard")
async def get_vendor_dashboard(
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db)
):
    """
    Get vendor dashboard summary with today's stats, vehicles, drivers, and recent trips
    """
    if current_user.role != UserRole.VENDOR:
        raise HTTPException(status_code=403, detail="Access denied. Vendor role required.")
    
    vendor_id = current_user.id
    today = datetime.now().date()
    
    # 1. Today's Trip Stats
    trips_query = select(VendorTrip).where(
        and_(
            VendorTrip.vendor_id == vendor_id,
            func.date(VendorTrip.trip_date) == today
        )
    )
    result = await db.execute(trips_query)
    today_trips_list = result.scalars().all()
    
    completed = sum(1 for t in today_trips_list if t.status == 'completed')
    pending = sum(1 for t in today_trips_list if t.status == 'pending')
    cancelled = sum(1 for t in today_trips_list if t.status == 'cancelled')
    total = len(today_trips_list)
    
    # 2. Payout Summary (Today)
    total_payout = round(sum(t.calculated_amount for t in today_trips_list if t.status == 'completed'), 2)
    base_amount = round(sum(t.base_amount or 0 for t in today_trips_list if t.status == 'completed'), 2)
    extra_charges = round(sum(t.extra_charges or 0 for t in today_trips_list if t.status == 'completed'), 2)
    incentives = 0  # Placeholder logic for incentives
    
    # 3. Vehicles with driver names and real utilization
    vehicles_query = select(Vehicle).where(Vehicle.vendor_id == vendor_id)
    v_result = await db.execute(vehicles_query)
    vehicles = v_result.scalars().all()
    
    vehicle_responses = []
    for v in vehicles:
        # Get assigned driver for this vehicle from recent trips
        driver_query = select(Driver).join(VendorTrip).where(
            and_(
                VendorTrip.vehicle_id == v.id,
                VendorTrip.vendor_id == vendor_id
            )
        ).order_by(desc(VendorTrip.trip_date)).limit(1)
        d_result = await db.execute(driver_query)
        assigned_driver = d_result.scalar_one_or_none()
        
        # Calculate utilization: trips completed today / total possible
        vehicle_trips_today = sum(1 for t in today_trips_list if t.vehicle_id == v.id)
        utilization = min(int((vehicle_trips_today / 8) * 100), 100) if vehicle_trips_today > 0 else 0
        
        vehicle_responses.append({
            "id": str(v.vehicle_number),
            "type": v.vehicle_type,
            "driver": assigned_driver.name if assigned_driver else "Unassigned",
            "status": v.status.capitalize(),
            "utilization": utilization,
            "rating": float(v.rating or 0)
        })

    # 4. Drivers with today's trips calculated
    drivers_query = select(Driver).where(Driver.vendor_id == vendor_id)
    d_result = await db.execute(drivers_query)
    drivers = d_result.scalars().all()
    
    driver_responses = []
    for d in drivers:
        # Calculate today's trips for this driver
        driver_today_trips = sum(1 for t in today_trips_list if t.driver_id == d.id)
        
        # Get assigned vehicle
        vehicle_query = select(Vehicle).join(VendorTrip).where(
            and_(
                VendorTrip.driver_id == d.id,
                VendorTrip.vendor_id == vendor_id
            )
        ).order_by(desc(VendorTrip.trip_date)).limit(1)
        v_result = await db.execute(vehicle_query)
        assigned_vehicle = v_result.scalar_one_or_none()
        
        driver_responses.append({
            "id": d.id,
            "name": d.name,
            "vehicle": assigned_vehicle.vehicle_number if assigned_vehicle else "Unassigned",
            "rating": float(d.rating or 0),
            "todayTrips": driver_today_trips,
            "earnings": round(float(d.total_earnings or 0), 2),
            "status": d.status
        })

    # 5. Recent Trips with client and vehicle names
    recent_query = select(VendorTrip).where(VendorTrip.vendor_id == vendor_id).order_by(desc(VendorTrip.trip_date)).limit(5)
    r_result = await db.execute(recent_query)
    recent_trips = r_result.scalars().all()
    
    recent_trips_response = []
    for t in recent_trips:
        # Get client name
        if t.client_id:
            client_query = select(User).where(User.id == t.client_id)
            c_result = await db.execute(client_query)
            client = c_result.scalar_one_or_none()
            client_name = client.name if client else "Unknown Client"
        else:
            client_name = "Walk-in"
        
        # Get vehicle number
        if t.vehicle_id:
            vehicle_query = select(Vehicle).where(Vehicle.id == t.vehicle_id)
            v_result = await db.execute(vehicle_query)
            vehicle = v_result.scalar_one_or_none()
            vehicle_name = vehicle.vehicle_number if vehicle else "Unknown"
        else:
            vehicle_name = "Unassigned"
        
        recent_trips_response.append({
            "id": f"TRIP-{t.id}",
            "time": t.trip_time or "00:00",
            "client": client_name,
            "route": f"{t.pickup_location} → {t.dropoff_location}",
            "vehicle": vehicle_name,
            "distance": round(float(t.distance), 2),
            "amount": round(float(t.calculated_amount), 2),
            "status": t.status
        })

    return {
        "todayTrips": {
            "completed": completed,
            "pending": pending,
            "cancelled": cancelled,
            "total": total
        },
        "payoutSummary": {
            "totalPayout": round(float(total_payout), 2),
            "baseAmount": round(float(base_amount), 2),
            "incentives": round(float(incentives), 2),
            "extraCharges": round(float(extra_charges), 2)
        },
        "vehicles": vehicle_responses,
        "drivers": driver_responses,
        "recentTrips": recent_trips_response
    }


@router.get("/trips")
async def get_vendor_trips(
    status: Optional[str] = Query(None, description="Filter by status"),
    start_date: Optional[datetime] = Query(None),
    end_date: Optional[datetime] = Query(None),
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db)
):
    """
    Get all trips for vendor with optional filters
    """
    if current_user.role != UserRole.VENDOR:
        raise HTTPException(status_code=403, detail="Access denied. Vendor role required.")
    
    vendor_id = current_user.id
    
    query = select(VendorTrip).where(VendorTrip.vendor_id == vendor_id)
    
    if status:
        query = query.where(VendorTrip.status == status)
    if start_date:
        query = query.where(VendorTrip.trip_date >= start_date)
    if end_date:
        query = query.where(VendorTrip.trip_date <= end_date)
    
    result = await db.execute(query.order_by(desc(VendorTrip.trip_date)))
    trips = result.scalars().all()
    
    response = []
    for t in trips:
        # Get client name
        if t.client_id:
            client_query = select(User).where(User.id == t.client_id)
            c_result = await db.execute(client_query)
            client = c_result.scalar_one_or_none()
            client_name = client.name if client else "Unknown Client"
        else:
            client_name = "Walk-in"
        
        # Get driver details
        if t.driver_id:
            driver_query = select(Driver).where(Driver.id == t.driver_id)
            d_result = await db.execute(driver_query)
            driver = d_result.scalar_one_or_none()
            driver_name = driver.name if driver else "Unknown Driver"
            driver_phone = getattr(driver, 'phone', '') if driver else ''
        else:
            driver_name = "Unassigned"
            driver_phone = ''
        
        # Get vehicle details
        if t.vehicle_id:
            vehicle_query = select(Vehicle).where(Vehicle.id == t.vehicle_id)
            v_result = await db.execute(vehicle_query)
            vehicle = v_result.scalar_one_or_none()
            vehicle_number = vehicle.vehicle_number if vehicle else "Unknown"
            vehicle_type = vehicle.vehicle_type if vehicle else "Unknown"
        else:
            vehicle_number = "Unassigned"
            vehicle_type = "Unknown"
        
        response.append({
            "id": f"TRIP-{t.id}",
            "date": t.trip_date.strftime("%Y-%m-%d") if t.trip_date else "",
            "time": t.trip_time or "00:00",
            "client": client_name,
            "employee": "N/A",  # Not available in current schema
            "empId": "N/A",
            "route": {
                "pickup": t.pickup_location,
                "drop": t.dropoff_location,
                "waypoints": []  # Not in schema yet
            },
            "distance": round(float(t.distance), 2),
            "duration": int(t.duration) if t.duration else 0,
            "vehicle": {
                "id": f"VH{t.vehicle_id}" if t.vehicle_id else "N/A",
                "type": vehicle_type,
                "number": vehicle_number
            },
            "driver": {
                "id": f"DR{t.driver_id}" if t.driver_id else "N/A",
                "name": driver_name,
                "phone": driver_phone
            },
            "billing": {
                "baseAmount": round(float(t.base_amount or 0), 2),
                "extraKm": 0,  # Calculate if needed
                "extraKmRate": 0,
                "extraKmAmount": 0,
                "extraHours": 0,
                "extraHourRate": 0,
                "extraHourAmount": 0,
                "nightCharges": 0,
                "holidayCharges": 0,
                "totalAmount": round(float(t.calculated_amount), 2)
            },
            "status": t.status,
            "disputeStatus": t.dispute_status,
            "disputeReason": t.dispute_reason,
            "completedAt": t.completed_at.strftime("%Y-%m-%d %I:%M %p") if t.completed_at else None,
            "payoutStatus": "pending"  # Not in schema yet
        })
    
    return response


@router.get("/vehicles", response_model=List[VehicleResponse])
async def get_vendor_vehicles(
    status: Optional[str] = Query(None, description="Filter by status"),
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db)
):
    """
    Get all vehicles for vendor
    """
    if current_user.role != UserRole.VENDOR:
        raise HTTPException(status_code=403, detail="Access denied. Vendor role required.")
    
    vendor_id = current_user.id
    
    query = select(Vehicle).where(Vehicle.vendor_id == vendor_id)
    
    if status:
        query = query.where(Vehicle.status == status)
    
    result = await db.execute(query.order_by(desc(Vehicle.created_at)))
    vehicles = result.scalars().all()
    
    response = []
    for v in vehicles:
        response.append({
            "id": str(v.vehicle_number),
            "type": v.vehicle_type,
            "driver": "Assigned",
            "status": v.status.capitalize(),
            "utilization": 85,
            "rating": float(v.rating or 0)
        })
    
    return response


@router.get("/drivers", response_model=List[DriverResponse])
async def get_vendor_drivers(
    status: Optional[str] = Query(None, description="Filter by status"),
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db)
):
    """
    Get all drivers for vendor
    """
    if current_user.role != UserRole.VENDOR:
        raise HTTPException(status_code=403, detail="Access denied. Vendor role required.")
    
    vendor_id = current_user.id
    
    query = select(Driver).where(Driver.vendor_id == vendor_id)
    
    if status:
        query = query.where(Driver.status == status)
    
    result = await db.execute(query.order_by(desc(Driver.created_at)))
    drivers = result.scalars().all()
    
    response = []
    for d in drivers:
        response.append({
            "id": d.id,
            "name": d.name,
            "vehicle": "Assigned",
            "rating": float(d.rating or 0),
            "todayTrips": d.total_trips,
            "earnings": round(float(d.total_earnings or 0), 2),
            "status": d.status
        })
    
    return response


@router.get("/billing/monthly")
async def get_monthly_billing(
    month: Optional[str] = Query(None, description="Month in YYYY-MM format"),
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db)
):
    """Calculate monthly billing/payout for vendor based on completed trips"""
    if current_user.role != UserRole.VENDOR:
        raise HTTPException(status_code=403, detail="Vendor role required")
    
    vendor_id = current_user.id
    
    # Default to current month
    if not month:
        month = datetime.now().strftime("%Y-%m")
    
    year, month_num = map(int, month.split('-'))
    
    # Get trips for the month
    from sqlalchemy import extract
    
    query = select(VendorTrip).where(
        VendorTrip.vendor_id == vendor_id,
        extract('year', VendorTrip.trip_date) == year,
        extract('month', VendorTrip.trip_date) == month_num
    )
    
    result = await db.execute(query)
    trips = result.scalars().all()
    
    total_trips = len(trips)
    completed_trips = [t for t in trips if t.status == 'completed']
    
    # Calculate detailed breakdown
    total_km = round(sum(float(t.distance) for t in completed_trips), 2)
    total_duration_mins = sum(int(t.duration or 0) for t in completed_trips)
    total_duration_hours = round(total_duration_mins / 60, 2)
    
    # Calculate base charges (per km)
    base_km_rate = 12.0
    base_amount = round(total_km * base_km_rate, 2)
    
    # Calculate extra hour charges
    extra_hour_rate = 75.0
    extra_hour_charges = round(total_duration_hours * extra_hour_rate, 2)
    
    # Calculate incentives (night trips, performance, etc.)
    night_trips = sum(1 for t in completed_trips if t.trip_time and '20:' <= t.trip_time <= '23:59' or '00:00' <= t.trip_time < '06:00')
    night_trip_bonus = round(night_trips * 50.0, 2)  # ₹50 per night trip
    
    # Performance bonus (if > 10 trips in month)
    performance_bonus = 500.0 if len(completed_trips) >= 10 else 0
    
    total_incentives = round(night_trip_bonus + performance_bonus, 2)
    
    # Total payout
    total_payout = round(base_amount + extra_hour_charges + total_incentives, 2)
    
    # Build incentive breakdown
    incentive_breakdown = {
        "nightTrips": night_trip_bonus,
        "performanceBonus": performance_bonus,
        "extraHours": extra_hour_charges
    }
    
    # Payout history
    history_query = select(
        extract('year', VendorTrip.trip_date).label('year'),
        extract('month', VendorTrip.trip_date).label('month'),
        func.count(VendorTrip.id).label('trip_count'),
        func.sum(VendorTrip.distance).label('total_km'),
        func.sum(VendorTrip.duration).label('total_duration')
    ).where(
        VendorTrip.vendor_id == vendor_id,
        VendorTrip.status == 'completed'
    ).group_by(
        extract('year', VendorTrip.trip_date),
        extract('month', VendorTrip.trip_date)
    ).order_by(
        extract('year', VendorTrip.trip_date).desc(),
        extract('month', VendorTrip.trip_date).desc()
    ).limit(6)
    
    history_result = await db.execute(history_query)
    payout_history = []
    
    for row in history_result:
        month_str = f"{int(row.year)}-{int(row.month):02d}"
        hist_km = round(float(row.total_km) if row.total_km else 0, 2)
        hist_duration = round(float(row.total_duration or 0) / 60, 2)
        
        hist_base = round(hist_km * base_km_rate, 2)
        hist_extra = round(hist_duration * extra_hour_rate, 2)
        hist_total = round(hist_base + hist_extra, 2)
        
        payout_history.append({
            "month": month_str,
            "trips": row.trip_count,
            "baseAmount": hist_base,
            "extraCharges": hist_extra,
            "incentives": 0,
            "totalPayout": hist_total,
            "payoutStatus": "paid" if month_str < month else "pending",
            "paidDate": None
        })
    
    # Format month names for trends
    month_names = ['Jan', 'Feb', 'Mar', 'Apr', 'May', 'Jun', 'Jul', 'Aug', 'Sep', 'Oct', 'Nov', 'Dec']
    payout_trends = []
    for h in payout_history:
        y, m = map(int, h["month"].split('-'))
        payout_trends.append({
            "month": month_names[m-1],
            "amount": h["totalPayout"],
            "trips": h["trips"]
        })
    
    return {
        "currentMonth": {
            "month": month,
            "totalPayout": total_payout,
            "baseAmount": base_amount,
            "incentives": total_incentives,
            "extraCharges": extra_hour_charges,
            "payoutStatus": "pending",
            "trips": {
                "total": total_trips,
                "completed": len(completed_trips),
                "baseKm": total_km,
                "extraKm": 0,
                "extraHours": total_duration_hours
            },
            "breakdown": {
                "baseKmRate": base_km_rate,
                "extraKmRate": 18.0,
                "extraHourRate": extra_hour_rate,
                "nightTripBonus": night_trip_bonus,
                "performanceBonus": performance_bonus
            }
        },
        "payoutHistory": payout_history,
        "payoutTrends": payout_trends,
        "incentiveBreakdown": incentive_breakdown
    }


@router.get("/reports", response_model=VendorReportsResponse)
async def get_vendor_reports(
    month: str = Query(..., description="Month in YYYY-MM format"),
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db)
):
    """
    Get aggregated vendor reports for a specific month
    """
    if current_user.role != UserRole.VENDOR:
        raise HTTPException(status_code=403, detail="Access denied. Vendor role required.")
    
    vendor_id = current_user.id
    year, month_num = map(int, month.split('-'))
    
    # Get trips for the month
    trips_query = select(VendorTrip).where(
        and_(
            VendorTrip.vendor_id == vendor_id,
            extract('year', VendorTrip.trip_date) == year,
            extract('month', VendorTrip.trip_date) == month_num
        )
    )
    result = await db.execute(trips_query)
    trips = result.scalars().all()
    
    total_trips = len(trips)
    completed_trips = sum(1 for t in trips if t.status == 'completed')
    cancelled_trips = sum(1 for t in trips if t.status == 'cancelled')
    disputed_trips = sum(1 for t in trips if t.dispute_status == 'disputed')
    
    total_earnings = round(sum(t.calculated_amount for t in trips if t.status == 'completed'), 2)
    
    # Calculate utilization (mock logic for now as we don't track hours perfectly)
    utilization_rate = 85.0 if total_trips > 0 else 0.0
    
    # Calculate on-time performance (mock logic)
    on_time_performance = 95.0 if total_trips > 0 else 0.0
    
    # 1. Summary
    summary = {
        "month": month,
        "totalTrips": total_trips,
        "completedTrips": completed_trips,
        "disputedTrips": disputed_trips,
        "cancelledTrips": cancelled_trips,
        "totalEarnings": total_earnings,
        "avgRating": 4.8, # Mock rating
        "utilizationRate": utilization_rate,
        "onTimePerformance": on_time_performance
    }
    
    # 2. Trip Reports (Daily breakdown)
    # Group by date
    daily_stats = {}
    for t in trips:
        date_str = t.trip_date.strftime("%Y-%m-%d")
        if date_str not in daily_stats:
            daily_stats[date_str] = {
                "total": 0, "completed": 0, "cancelled": 0, 
                "distance": 0, "earnings": 0, "disputes": 0, "vehicles": set()
            }
        
        stats = daily_stats[date_str]
        stats["total"] += 1
        if t.status == 'completed':
            stats["completed"] += 1
            stats["earnings"] += float(t.calculated_amount)
            stats["distance"] += float(t.distance)
        elif t.status == 'cancelled':
            stats["cancelled"] += 1
            
        if t.dispute_status == 'disputed':
            stats["disputes"] += 1
            
        if t.vehicle_id:
            # Get vehicle number (need query or cache, for now use ID)
            stats["vehicles"].add(f"VH{t.vehicle_id}")

    trip_reports = []
    for date_str, stats in daily_stats.items():
        avg_dist = round(stats["distance"] / stats["completed"], 2) if stats["completed"] > 0 else 0
        trip_reports.append({
            "date": date_str,
            "totalTrips": stats["total"],
            "completedTrips": stats["completed"],
            "cancelledTrips": stats["cancelled"],
            "averageDistance": avg_dist,
            "totalEarnings": round(stats["earnings"], 2),
            "disputes": stats["disputes"],
            "vehicles": list(stats["vehicles"])
        })
    
    trip_reports.sort(key=lambda x: x["date"], reverse=True)
    
    # 3. Earnings Reports (reuse logic from monthly billing)
    # We'll just return the current month + previous 2 months
    earnings_reports = []
    for i in range(3):
        # Calculate month
        d = date(year, month_num, 1) - timedelta(days=i*30) # Approx
        m_str = d.strftime("%Y-%m")
        y, m = d.year, d.month
        
        # Query for this month
        m_query = select(VendorTrip).where(
            and_(
                VendorTrip.vendor_id == vendor_id,
                extract('year', VendorTrip.trip_date) == y,
                extract('month', VendorTrip.trip_date) == m,
                VendorTrip.status == 'completed'
            )
        )
        m_result = await db.execute(m_query)
        m_trips = m_result.scalars().all()
        
        if not m_trips and i > 0: continue # Skip empty past months if no data
        
        m_total_km = sum(float(t.distance) for t in m_trips)
        m_base = round(m_total_km * 12.0, 2)
        m_earnings = round(sum(float(t.calculated_amount) for t in m_trips), 2)
        
        earnings_reports.append({
            "month": m_str,
            "baseEarnings": m_base,
            "extraKmEarnings": 0, # Simplified
            "extraHourEarnings": round(m_earnings - m_base, 2), # Simplified
            "incentiveEarnings": 0,
            "totalEarnings": m_earnings,
            "trips": len(m_trips),
            "avgEarningsPerTrip": round(m_earnings / len(m_trips), 2) if m_trips else 0
        })
        
    # 4. Performance Reports (Drivers)
    drivers_query = select(Driver).where(Driver.vendor_id == vendor_id)
    d_result = await db.execute(drivers_query)
    drivers = d_result.scalars().all()
    
    performance_reports = []
    for d in drivers:
        # Get trips for this driver in this month
        d_trips = [t for t in trips if t.driver_id == d.id]
        d_completed = [t for t in d_trips if t.status == 'completed']
        d_earnings = sum(float(t.calculated_amount) for t in d_completed)
        
        performance_reports.append({
            "driver": d.name,
            "vehicle": "Assigned", # Simplified
            "trips": len(d_trips),
            "completedTrips": len(d_completed),
            "rating": float(d.rating or 0),
            "onTime": 95.0, # Mock
            "earnings": round(d_earnings, 2),
            "disputes": sum(1 for t in d_trips if t.dispute_status == 'disputed')
        })
        
    # 5. Vehicle Utilization
    vehicles_query = select(Vehicle).where(Vehicle.vendor_id == vendor_id)
    v_result = await db.execute(vehicles_query)
    vehicles = v_result.scalars().all()
    
    vehicle_utilization = []
    for v in vehicles:
        v_trips = [t for t in trips if t.vehicle_id == v.id]
        v_completed = [t for t in v_trips if t.status == 'completed']
        v_earnings = sum(float(t.calculated_amount) for t in v_completed)
        
        vehicle_utilization.append({
            "vehicle": v.vehicle_number,
            "type": v.vehicle_type,
            "totalHours": 720, # 30 days * 24h
            "activeHours": sum(int(t.duration) for t in v_completed) // 60,
            "utilization": 85.0, # Mock
            "trips": len(v_trips),
            "earnings": round(v_earnings, 2),
            "maintenanceHours": 0
        })

    return {
        "summary": summary,
        "tripReports": trip_reports,
        "earningsReports": earnings_reports,
        "performanceReports": performance_reports,
        "vehicleUtilization": vehicle_utilization
    }
