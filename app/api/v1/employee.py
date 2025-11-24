"""
Employee API Router - Employee billing and trip endpoints
"""
from fastapi import APIRouter, Depends, HTTPException, status, Query
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select, func
from typing import Optional, List
from datetime import datetime, timedelta, date

from app.core.database import get_db
from app.core.auth import get_current_employee
from app.models.client_models import ClientEmployee, Trip, Client
from app.schemas.employee_schema import (
    EmployeeDashboardResponse,
    EmployeeTripsResponse,
    MonthlyReportResponse,
    IncentiveHistoryResponse,
    EmployeeExportRequest,
    EmployeeExportResponse
)


router = APIRouter()


# ========== Profile Endpoint ==========

@router.get("/profile")
async def get_employee_profile(
    employee_id: str = Depends(get_current_employee),
    db: AsyncSession = Depends(get_db)
):
    """Get employee profile details"""
    
    # Fetch employee with client details
    query = select(ClientEmployee, Client).join(
        Client, ClientEmployee.client_id == Client.id
    ).where(ClientEmployee.employee_id == employee_id)
    
    result = await db.execute(query)
    row = result.first()
    
    if not row:
        raise HTTPException(status_code=404, detail="Employee profile not found")
        
    employee, client = row
    
    # Return formatted profile data matching frontend expectations
    return {
        "name": employee.name,
        "employee_id": employee.employee_id,
        "email": employee.email,
        "phone": employee.phone_number or "N/A",
        "client": client.name,
        "department": employee.department or "N/A",
        "shift_timings": {
            "start": employee.shift_start_time or "09:00 AM",
            "end": employee.shift_end_time or "06:00 PM"
        }
    }


# ========== Dashboard Endpoint ==========

@router.get("/dashboard")
async def get_employee_dashboard(
    employee_id: str = Depends(get_current_employee),
    db: AsyncSession = Depends(get_db)
) -> EmployeeDashboardResponse:
    """Get complete employee dashboard data for the authenticated employee"""
    
    query = select(ClientEmployee, Client).join(
        Client, ClientEmployee.client_id == Client.id
    ).where(ClientEmployee.employee_id == employee_id)
    
    result = await db.execute(query)
    row = result.first()
    
    if not row:
        raise HTTPException(status_code=404, detail=f"Employee profile {employee_id} not found")
    
    employee, client = row
    
    # Get current month
    current_date = datetime.utcnow().date()
    first_day_of_month = current_date.replace(day=1)
    
    # Fetch trips for the current month with vendor name (via BillingModel or direct join if available)
    # Since we don't have a direct Vendor table linked here easily without circular imports or complex joins,
    # we'll fetch the billing model to get vendor_id and then potentially map it.
    # For now, we'll stick to basic trip data and improve vendor name if possible.
    
    trips_result = await db.execute(
        select(Trip).where(
            Trip.employee_id == employee_id,
            Trip.trip_date >= first_day_of_month
        ).order_by(Trip.trip_date.desc()).limit(10)
    )
    trips = trips_result.scalars().all()
    
    # Calculate monthly stats from trips
    stats_result = await db.execute(
        select(
            func.count(Trip.id).label('total_trips'),
            func.sum(Trip.incentive_amount).label('total_incentives'),
            func.sum(Trip.extra_hours).label('total_extra_hours'),
            func.avg(Trip.duration_minutes).label('avg_duration'),
            func.sum(Trip.duration_minutes).label('total_duration')
        ).where(
            Trip.employee_id == employee_id,
            Trip.trip_date >= first_day_of_month
        )
    )
    stats = stats_result.one()
    
    # Calculate overtime stats
    overtime_trips = [t for t in trips if t.extra_hours and float(t.extra_hours) > 0]
    total_overtime_hours = sum(float(t.extra_hours) for t in overtime_trips if t.extra_hours)
    
    # Get incentive breakdown
    extra_hours_bonus = sum(float(t.incentive_amount) for t in trips if t.incentive_reason and 'extra' in t.incentive_reason.lower())
    
    # Build recent trips for response
    recent_trips = []
    for trip in trips[:3]:  # Last 3 trips
        recent_trips.append({
            "id": str(trip.id),
            "date": trip.trip_date.isoformat(),
            "time": trip.pickup_time or "N/A",
            "vendor": f"Vendor {trip.vendor_id}", # Placeholder until we add vendor join
            "driver": "N/A",
            "pickup": trip.pickup_location or "N/A",
            "drop": trip.drop_location or "N/A",
            "distance": float(trip.distance_km) if trip.distance_km else 0,
            "duration": trip.duration_minutes or 0,
            "scheduled_duration": 35,  # Default
            "overtime": int(float(trip.extra_hours) * 60) if trip.extra_hours else 0,
            "incentive_earned": float(trip.incentive_amount) if trip.incentive_amount else 0,
            "status": trip.status or "completed",
            "notes": trip.notes or ""
        })
    
    # Calculate working days (unique dates with trips)
    working_days = len(set(t.trip_date for t in trips))
    
    # Calculate daily trip counts for current month (Trip Trend)
    import calendar
    daily_counts = {}
    _, num_days = calendar.monthrange(current_date.year, current_date.month)
    for day in range(1, num_days + 1):
        fmt_date = f"{current_date.month:02d}-{day:02d}"
        daily_counts[fmt_date] = 0

    # Fetch all trips for the month for the chart
    all_month_trips_result = await db.execute(
        select(Trip).where(
            Trip.employee_id == employee_id,
            Trip.trip_date >= first_day_of_month
        )
    )
    all_month_trips = all_month_trips_result.scalars().all()
    
    for trip in all_month_trips:
        fmt_date = f"{trip.trip_date.month:02d}-{trip.trip_date.day:02d}"
        if fmt_date in daily_counts:
            daily_counts[fmt_date] += 1
            
    trip_trend = [{"date": k, "trips": v} for k, v in daily_counts.items()]

    # Calculate incentive trend (last 6 months)
    # Group by year and month manually since trip_date is a Date, not timestamp
    six_months_ago = first_day_of_month - timedelta(days=180)
    
    from sqlalchemy import extract, cast, String
    
    incentive_trend_query = select(
        extract('year', Trip.trip_date).label('year'),
        extract('month', Trip.trip_date).label('month'),
        func.sum(Trip.incentive_amount).label('amount')
    ).where(
        Trip.employee_id == employee_id,
        Trip.trip_date >= six_months_ago
    ).group_by(
        extract('year', Trip.trip_date),
        extract('month', Trip.trip_date)
    ).order_by(
        extract('year', Trip.trip_date),
        extract('month', Trip.trip_date)
    )
    
    trend_result = await db.execute(incentive_trend_query)
    trend_rows = trend_result.all()
    
    incentive_trend = []
    for row in trend_rows:
        # Convert month number to month name
        month_names = ['Jan', 'Feb', 'Mar', 'Apr', 'May', 'Jun', 'Jul', 'Aug', 'Sep', 'Oct', 'Nov', 'Dec']
        month_name = month_names[int(row.month) - 1] if row.month else 'Unknown'
        incentive_trend.append({
            "month": month_name,
            "amount": float(row.amount) if row.amount else 0
        })

    return EmployeeDashboardResponse(
        employee_id=employee_id,
        personal_info={
            "name": employee.name,
            "emp_id": employee.employee_id,
            "department": employee.department or "N/A",
            "company": client.name,
            "join_date": employee.created_at.strftime("%Y-%m-%d") if employee.created_at else "N/A"
        },
        incentive_summary={
            "total_earned": float(stats.total_incentives) if stats.total_incentives else 0,
            "this_month": float(stats.total_incentives) if stats.total_incentives else 0,
            "extra_hours": extra_hours_bonus,
            "late_shifts": 0,  # TODO: Calculate based on trip times
            "weekend_work": 0,  # TODO: Calculate based on weekend trips
            "overtime_bonus": float(stats.total_incentives) if stats.total_incentives else 0
        },
        recent_trips=recent_trips,
        monthly_stats={
            "total_trips": stats.total_trips or 0,
            "on_time_trips": stats.total_trips or 0,  # TODO: Calculate based on delays
            "delayed_trips": 0,
            "avg_commute_duration": int(stats.avg_duration) if stats.avg_duration else 0,
            "total_commute_time": int(stats.total_duration) if stats.total_duration else 0,
            "working_days_attended": working_days,
            "overtime_days": len(overtime_trips)
        },
        delays_overtime={
            "avg_delay": 0,
            "max_delay": 0,
            "total_overtime_hours": total_overtime_hours,
            "overtime_reasons": [
                {
                    "reason": trip.work_type or "Regular work",
                    "count": 1,
                    "hours": float(trip.extra_hours) if trip.extra_hours else 0
                }
                for trip in overtime_trips[:3]
            ] if overtime_trips else []
        },
        chart_data={
            "tripTrend": trip_trend,
            "incentiveTrend": incentive_trend
        }
    )


# ========== Trip History Endpoint ==========

@router.get("/trips")
async def get_employee_trips(
    start_date: Optional[str] = None,
    end_date: Optional[str] = None,
    vendor: Optional[str] = None,
    trip_type: Optional[str] = None,
    limit: int = Query(default=50, le=200),
    offset: int = Query(default=0, ge=0),
    employee_id: str = Depends(get_current_employee),
    db: AsyncSession = Depends(get_db)
) -> EmployeeTripsResponse:
    """Search and filter employee trips"""
    
    # Build query
    query = select(Trip).where(Trip.employee_id == employee_id)
    
    if start_date:
        query = query.where(Trip.trip_date >= datetime.strptime(start_date, "%Y-%m-%d").date())
    if end_date:
        query = query.where(Trip.trip_date <= datetime.strptime(end_date, "%Y-%m-%d").date())
    if vendor:
        query = query.where(Trip.vendor_id == vendor)
    
    # Count total
    count_query = select(func.count()).select_from(query.subquery())
    total_result = await db.execute(count_query)
    total_count = total_result.scalar_one()
    
    # Apply pagination
    query = query.order_by(Trip.trip_date.desc()).limit(limit).offset(offset)
    
    result = await db.execute(query)
    trips = result.scalars().all()
    
    # Transform to response format
    trip_list = []
    for trip in trips:
        trip_list.append({
            "id": str(trip.id),
            "date": trip.trip_date.isoformat(),
            "time": trip.pickup_time or "N/A",
            "type": "Commute", # Default
            "vendor": {
                "name": f"Vendor {trip.vendor_id}",
                "driver": "N/A",
                "vehicle": "N/A"
            },
            "route": {
                "pickup": trip.pickup_location or "N/A",
                "drop": trip.drop_location or "N/A",
                "distance": float(trip.distance_km) if trip.distance_km else 0
            },
            "timing": {
                "scheduled_duration": 35,
                "actual_duration": trip.duration_minutes or 0,
                "overtime": int(float(trip.extra_hours) * 60) if trip.extra_hours else 0,
                "delay_reason": None
            },
            "work_details": {
                "shift_start": trip.shift_start_time or "N/A",
                "shift_end": trip.shift_end_time or "N/A",
                "actual_end": trip.actual_end_time or "N/A",
                "extra_hours": float(trip.extra_hours) if trip.extra_hours else 0,
                "work_type": trip.work_type or "Regular"
            },
            "incentives": {
                "total": float(trip.incentive_amount) if trip.incentive_amount else 0
            },
            "notes": trip.notes or "",
            "status": trip.status or "completed"
        })
    
    return EmployeeTripsResponse(
        employee_id=employee_id,
        filters_applied={
            "start_date": start_date,
            "end_date": end_date,
            "vendor": vendor,
            "trip_type": trip_type
        },
        total_count=total_count,
        trips=trip_list,
        summary={
            "total_trips": total_count,
            "total_incentives": sum(t["incentives"]["total"] for t in trip_list),
            "total_extra_hours": sum(t["work_details"]["extra_hours"] for t in trip_list),
            "overtime_trips": sum(1 for t in trip_list if t["work_details"]["extra_hours"] > 0)
        }
    )


# ========== Monthly Report Endpoint ==========

@router.get("/report/monthly")
async def get_monthly_report(
    month: Optional[str] = Query(default=None, regex=r'^\d{4}-\d{2}$'),
    employee_id: str = Depends(get_current_employee),
    db: AsyncSession = Depends(get_db)
) -> MonthlyReportResponse:
    """Get monthly incentive statement"""
    
    if not month:
        month = datetime.utcnow().strftime("%Y-%m")
    
    # Parse month
    year, month_num = map(int, month.split('-'))
    start_date = date(year, month_num, 1)
    if month_num == 12:
        end_date = date(year + 1, 1, 1)
    else:
        end_date = date(year, month_num + 1, 1)
        
    # Fetch employee with client
    query = select(ClientEmployee, Client).join(
        Client, ClientEmployee.client_id == Client.id
    ).where(ClientEmployee.employee_id == employee_id)
    
    result = await db.execute(query)
    row = result.first()
    
    if not row:
        raise HTTPException(status_code=404, detail="Employee not found")
        
    employee, client = row
        
    # Fetch stats
    stats_result = await db.execute(
        select(
            func.count(Trip.id).label('total_trips'),
            func.sum(Trip.incentive_amount).label('total_incentives'),
            func.sum(Trip.extra_hours).label('total_extra_hours'),
            func.sum(Trip.duration_minutes).label('total_duration'),
            func.sum(Trip.distance_km).label('total_distance')
        ).where(
            Trip.employee_id == employee_id,
            Trip.trip_date >= start_date,
            Trip.trip_date < end_date
        )
    )
    stats = stats_result.one()
    
    # Calculate working days
    days_result = await db.execute(
        select(func.count(func.distinct(Trip.trip_date))).where(
            Trip.employee_id == employee_id,
            Trip.trip_date >= start_date,
            Trip.trip_date < end_date
        )
    )
    working_days = days_result.scalar_one()
    
    return MonthlyReportResponse(
        employee_id=employee_id,
        month=month,
        employee={
            "name": employee.name,
            "emp_id": employee.employee_id,
            "department": employee.department or "N/A",
            "company": client.name
        },
        summary={
            "total_incentives": float(stats.total_incentives) if stats.total_incentives else 0,
            "working_days": working_days,
            "total_trips": stats.total_trips or 0,
            "extra_hours": float(stats.total_extra_hours) if stats.total_extra_hours else 0,
            "overtime_days": 0 # TODO: Calculate
        },
        breakdown={
            "extra_hours_bonus": float(stats.total_incentives) if stats.total_incentives else 0, # Simplified
            "late_shift_bonus": 0,
            "weekend_work_bonus": 0,
            "overtime_bonus": 0
        },
        calculations={
            "extra_hours_rate": 50,
            "late_shift_rate": 25,
            "weekend_multiplier": 2.0,
            "overtime_threshold": 9
        },
        work_summary={
            "regular_hours": working_days * 8,
            "extra_hours": float(stats.total_extra_hours) if stats.total_extra_hours else 0,
            "total_hours": (working_days * 8) + (float(stats.total_extra_hours) if stats.total_extra_hours else 0),
            "average_daily": 8 + ((float(stats.total_extra_hours) if stats.total_extra_hours else 0) / working_days) if working_days > 0 else 0,
            "efficiency": 100,
            "attendance_rate": 100
        },
        trip_summary={
            "total_trips": stats.total_trips or 0,
            "morning_commute": int((stats.total_trips or 0) / 2),
            "evening_return": int((stats.total_trips or 0) / 2),
            "avg_distance": (float(stats.total_distance) / stats.total_trips) if stats.total_trips else 0,
            "total_distance": float(stats.total_distance) if stats.total_distance else 0,
            "on_time_trips": stats.total_trips or 0,
            "delayed_trips": 0,
            "avg_delay": 0
        }
    )


# ========== Incentive History Endpoint ==========

@router.get("/incentive-history")
async def get_incentive_history(
    months: int = Query(default=6, ge=1, le=12),
    employee_id: str = Depends(get_current_employee),
    db: AsyncSession = Depends(get_db)
) -> IncentiveHistoryResponse:
    """Get historical incentive data"""
    
    # Mock history for now, but could be calculated from DB
    mock_history = [
        {
            "month": "2024-11",
            "total_incentives": 1250,
            "extra_hours": 24.5,
            "extra_hours_bonus": 850,
            "late_shifts": 8,
            "late_shift_bonus": 200,
            "weekend_days": 3,
            "weekend_bonus": 150,
            "overtime_days": 8,
            "overtime_bonus": 50
        }
    ]
    
    return IncentiveHistoryResponse(
        employee_id=employee_id,
        period_months=months,
        history=mock_history
    )


# ========== Export Endpoint ==========

# ========== Export Endpoint ==========

@router.post("/export")
async def export_employee_report(
    request: EmployeeExportRequest,
    employee_id: str = Depends(get_current_employee),
    db: AsyncSession = Depends(get_db)
) -> EmployeeExportResponse:
    """Generate and export employee report"""
    
    # Reuse get_monthly_report logic to fetch data
    # In a real app, we might refactor this into a service method to avoid duplication
    # For now, we'll call the logic directly or simulate the data structure
    
    # Fetch report data (reusing logic from get_monthly_report)
    # Note: We need to await the result of the endpoint function if we were to call it, 
    # but since it depends on Depends, it's cleaner to extract the logic.
    # For this implementation, we will fetch the data again.
    
    month = request.month
    if not month:
        month = datetime.utcnow().strftime("%Y-%m")
        
    # Parse month
    year, month_num = map(int, month.split('-'))
    start_date = date(year, month_num, 1)
    if month_num == 12:
        end_date = date(year + 1, 1, 1)
    else:
        end_date = date(year, month_num + 1, 1)
        
    # Fetch employee
    result = await db.execute(
        select(ClientEmployee, Client).join(
            Client, ClientEmployee.client_id == Client.id
        ).where(ClientEmployee.employee_id == employee_id)
    )
    row = result.first()
    
    if not row:
        raise HTTPException(status_code=404, detail="Employee not found")
        
    employee, client = row
    
    # Fetch stats
    stats_result = await db.execute(
        select(
            func.count(Trip.id).label('total_trips'),
            func.sum(Trip.incentive_amount).label('total_incentives'),
            func.sum(Trip.extra_hours).label('total_extra_hours'),
            func.sum(Trip.duration_minutes).label('total_duration'),
            func.sum(Trip.distance_km).label('total_distance')
        ).where(
            Trip.employee_id == employee_id,
            Trip.trip_date >= start_date,
            Trip.trip_date < end_date
        )
    )
    stats = stats_result.one()
    
    # Calculate working days
    days_result = await db.execute(
        select(func.count(func.distinct(Trip.trip_date))).where(
            Trip.employee_id == employee_id,
            Trip.trip_date >= start_date,
            Trip.trip_date < end_date
        )
    )
    working_days = days_result.scalar_one()
    
    # Fetch trips for details
    trips_result = await db.execute(
        select(Trip).where(
            Trip.employee_id == employee_id,
            Trip.trip_date >= start_date,
            Trip.trip_date < end_date
        ).order_by(Trip.trip_date.desc())
    )
    trips = trips_result.scalars().all()
    
    # Prepare data for export
    export_data = {
        "month": month,
        "employee": {
            "name": employee.name,
            "emp_id": employee.employee_id,
            "department": employee.department or "N/A",
            "company": client.name
        },
        "summary": {
            "total_trips": stats.total_trips or 0,
            "total_incentives": float(stats.total_incentives) if stats.total_incentives else 0,
            "extra_hours": float(stats.total_extra_hours) if stats.total_extra_hours else 0,
            "working_days": working_days
        },
        "breakdown": {
            "extra_hours_bonus": float(stats.total_incentives) if stats.total_incentives else 0,
            "late_shift_bonus": 0,
            "weekend_work_bonus": 0,
            "overtime_bonus": 0
        },
        "trips": [
            {
                "date": t.trip_date.isoformat(),
                "time": t.pickup_time or "N/A",
                "vendor": {"name": f"Vendor {t.vendor_id}"},
                "route": {
                    "pickup": t.pickup_location or "N/A",
                    "drop": t.drop_location or "N/A",
                    "distance": float(t.distance_km) if t.distance_km else 0
                },
                "timing": {
                    "actual_duration": t.duration_minutes or 0
                },
                "incentives": {
                    "total": float(t.incentive_amount) if t.incentive_amount else 0
                },
                "status": t.status or "completed"
            }
            for t in trips
        ]
    }
    
    # Generate file
    from app.services.export_service import ExportService
    import os
    
    filename = f"EMP-RPT-{month}-{employee_id}.{request.format.lower()}"
    file_dir = os.path.join("app", "static", "reports")
    if not os.path.exists(file_dir):
        os.makedirs(file_dir)
        
    file_path = os.path.join(file_dir, filename)
    
    try:
        if request.format.lower() == 'pdf':
            ExportService.generate_pdf_report(export_data, file_path)
        elif request.format.lower() == 'xlsx':
            ExportService.generate_excel_report(export_data, file_path)
        else:
            raise HTTPException(status_code=400, detail="Unsupported format")
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Export failed: {str(e)}")
    
    # Return URL
    # Assuming the app is served at a base URL, we return the relative path
    download_url = f"/static/reports/{filename}"
    
    return EmployeeExportResponse(
        report_id=filename,
        download_url=download_url,
        expires_at=(datetime.utcnow() + timedelta(days=7)).isoformat() + "Z"
    )
