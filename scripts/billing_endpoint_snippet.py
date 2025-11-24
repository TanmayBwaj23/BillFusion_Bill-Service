"""
Vendor billing/payout calculation endpoint
"""
@router.get("/billing/monthly")
async def get_monthly_billing(
    month: Optional[str] = Query(None, description="Month in YYYY-MM format"),
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db)
):
    """
    Calculate monthly billing/payout for vendor based on completed trips
    """
    if current_user.role != UserRole.VENDOR:
        raise HTTPException(status_code=403, detail="Vendor role required")
    
    vendor_id = current_user.id
    
    # Default to current month if not specified
    if not month:
        from datetime import datetime
        month = datetime.now().strftime("%Y-%m")
    
    # Parse month
    year, month_num = map(int, month.split('-'))
    
    # Get all trips for the month
    from sqlalchemy import extract, func as sql_func
    
    query = select(VendorTrip).where(
        VendorTrip.vendor_id == vendor_id,
        extract('year', VendorTrip.trip_date) == year,
        extract('month', VendorTrip.trip_date) == month_num
    )
    
    result = await db.execute(query)
    trips = result.scalars().all()
    
    # Calculate totals
    total_trips = len(trips)
    completed_trips = [t for t in trips if t.status == 'completed']
    
    total_payout = sum(float(t.calculated_amount) for t in completed_trips)
    base_amount = sum(float(t.base_amount or 0) for t in completed_trips)
    extra_charges = total_payout - base_amount
    
    total_km = sum(float(t.distance) for t in completed_trips)
    total_duration = sum(int(t.duration or 0) for t in completed_trips)
    
    # Get payout history (last 6 months)
    history_query = select(
        extract('year', VendorTrip.trip_date).label('year'),
        extract('month', VendorTrip.trip_date).label('month'),
        sql_func.count(VendorTrip.id).label('trip_count'),
        sql_func.sum(VendorTrip.calculated_amount).label('total_amount'),
        sql_func.sum(VendorTrip.base_amount).label('base_amount')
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
        total_amt = float(row.total_amount) if row.total_amount else 0
        base_amt = float(row.base_amount) if row.base_amount else 0
        
        payout_history.append({
            "month": month_str,
            "trips": row.trip_count,
            "baseAmount": base_amt,
            "extraCharges": total_amt - base_amt,
            "incentives": 0,  # Placeholder
            "totalPayout": total_amt,
            "payoutStatus": "paid" if month_str < month else "pending",
            "paidDate": None
        })
    
    return {
        "currentMonth": {
            "month": month,
            "totalPayout": total_payout,
            "baseAmount": base_amount,
            "incentives": 0,  # Placeholder
            "extraCharges": extra_charges,
            "payoutStatus": "pending",
            "trips": {
                "total": total_trips,
                "completed": len(completed_trips),
                "baseKm": total_km,
                "extraKm": 0,
                "extraHours": total_duration / 60 if total_duration > 0 else 0
            },
            "breakdown": {
                "baseKmRate": 12,
                "extraKmRate": 18,
                "extraHourRate": 75,
                "nightTripBonus": 0,
                "holidayMultiplier": 1.5,
                "performanceBonus": 0
            }
        },
        "payoutHistory": payout_history,
        "payoutTrends": [
            {
                "month": h["month"],
                "amount": h["totalPayout"],
                "trips": h["trips"]
            }
            for h in payout_history
        ]
    }
