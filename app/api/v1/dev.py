"""
Seed Data Endpoint - Populates database with test data
"""
from fastapi import APIRouter, Depends
from sqlalchemy.ext.asyncio import AsyncSession
from datetime import datetime, date, timedelta
from decimal import Decimal
import random

from app.core.database import get_db
from app.models.client_models import Client, ClientVendorContract, ClientEmployee, Trip

router = APIRouter()


@router.post("/seed-database")
async def seed_database(db: AsyncSession = Depends(get_db)):
    """Seed database with comprehensive test data for all employees"""
    
    try:
        # Check if client already exists
        from sqlalchemy import select
        result = await db.execute(select(Client).where(Client.organization_code == "TECH001"))
        existing_client = result.scalar_one_or_none()
        
        if existing_client:
            return {
                "message": "Database already seeded",
                "client_id": existing_client.id,
                "note": "Use /api/v1/dev/reset-and-seed to clear and reseed"
            }
        
        # Create client
        client = Client(
            name="TechCorp Industries",
            organization_code="TECH001",
            contact_email="billing@techcorp.com",
            contact_phone="+91-80-12345678",
            address="Electronic City Phase 1, Bangalore, Karnataka - 560100",
            is_active=True
        )
        db.add(client)
        await db.flush()
        
        # Create vendor contracts
        contracts = [
            ClientVendorContract(
                client_id=client.id,
                vendor_id=1,
                contract_start_date=date(2024, 1, 1),
                contract_end_date=date(2025, 12, 31),
                monthly_budget=Decimal("400000.00"),
                status="active"
            ),
            ClientVendorContract(
                client_id=client.id,
                vendor_id=2,
                contract_start_date=date(2024, 2, 1),
                contract_end_date=date(2025, 12, 31),
                monthly_budget=Decimal("300000.00"),
                status="active"
            ),
            ClientVendorContract(
                client_id=client.id,
                vendor_id=3,
                contract_start_date=date(2024, 3, 1),
                contract_end_date=date(2025, 12, 31),
                monthly_budget=Decimal("350000.00"),
                status="active"
            )
        ]
        db.add_all(contracts)
        
        # Create employees with different profiles
        employees_data = [
            {
                "employee_id": "EMP001",
                "name": "John Doe",
                "email": "john.doe@techcorp.com",
                "department": "Engineering",
                "trip_frequency": "high",  # 2 trips/day
                "overtime_probability": 0.7  # 70% chance of overtime
            },
            {
                "employee_id": "EMP002",
                "name": "Jane Smith",
                "email": "jane.smith@techcorp.com",
                "department": "Marketing",
                "trip_frequency": "medium",  # 1-2 trips/day
                "overtime_probability": 0.4  # 40% chance of overtime
            },
            {
                "employee_id": "EMP003",
                "name": "Mike Johnson",
                "email": "mike.johnson@techcorp.com",
                "department": "Sales",
                "trip_frequency": "low",  # 1 trip/day
                "overtime_probability": 0.2  # 20% chance of overtime
            }
        ]
        
        employees = []
        for emp_data in employees_data:
            employee = ClientEmployee(
                client_id=client.id,
                employee_id=emp_data["employee_id"],
                name=emp_data["name"],
                email=emp_data["email"],
                department=emp_data["department"],
                is_active=True
            )
            db.add(employee)
            employees.append((employee, emp_data))
        
        await db.flush()
        
        # Generate trips for last 30 days for each employee
        trips = []
        vendors = [1, 2, 3]
        locations = [
            ("Electronic City Phase 1", "Koramangala Office"),
            ("Whitefield", "MG Road"),
            ("HSR Layout", "Indiranagar"),
            ("BTM Layout", "Koramangala"),
            ("Marathahalli", "Silk Board")
        ]
        
        for employee, emp_data in employees:
            for day_offset in range(30):
                trip_date = date.today() - timedelta(days=day_offset)
                
                # Skip weekends for some realism
                if trip_date.weekday() >= 5 and random.random() > 0.3:
                    continue
                
                # Determine number of trips based on frequency
                if emp_data["trip_frequency"] == "high":
                    num_trips = 2
                elif emp_data["trip_frequency"] == "medium":
                    num_trips = random.choice([1, 2])
                else:
                    num_trips = 1
                
                for trip_num in range(num_trips):
                    vendor_id = random.choice(vendors)
                    pickup_loc, drop_loc = random.choice(locations)
                    
                    is_morning = trip_num == 0
                    if is_morning:
                        pickup_time = f"0{random.randint(7, 9)}:{random.randint(0, 5)}0"
                        work_type_base = "Morning Commute"
                    else:
                        pickup_time = f"{random.randint(18, 20)}:{random.randint(0, 5)}0"
                        drop_loc, pickup_loc = pickup_loc, drop_loc  # Reverse for return
                        work_type_base = "Evening Return"
                    
                    # Calculate trip details
                    distance = round(random.uniform(12.0, 25.0), 2)
                    duration = random.randint(30, 70)
                    base_cost = Decimal(str(random.randint(150, 300)))
                    
                    # Determine if overtime based on employee profile
                    has_overtime = random.random() < emp_data["overtime_probability"]
                    
                    if has_overtime:
                        extra_hours = round(random.uniform(1.0, 4.0), 2)
                        work_types = ["Client Meeting", "Project Deadline", "Team Collaboration", "Production Issue"]
                        work_type = random.choice(work_types)
                        incentive_amount = Decimal(str(round(extra_hours * 50 + random.randint(20, 100), 2)))
                        incentive_reason = work_type
                    else:
                        extra_hours = 0
                        work_type = "Regular"
                        incentive_amount = Decimal("0")
                        incentive_reason = None
                    
                    trip = Trip(
                        client_id=client.id,
                        vendor_id=vendor_id,
                        employee_id=employee.employee_id,
                        billing_model_id=vendor_id,
                        trip_date=trip_date,
                        pickup_time=pickup_time,
                        drop_time=f"{int(pickup_time.split(':')[0]) + 1}:{pickup_time.split(':')[1]}",
                        pickup_location=pickup_loc,
                        drop_location=drop_loc,
                        distance_km=Decimal(str(distance)),
                        duration_minutes=duration,
                        base_cost=base_cost,
                        extra_cost=Decimal("0"),
                        total_cost=base_cost + incentive_amount,
                        trip_type="incentive_applied" if has_overtime else "package_included",
                        billing_model_type="Package",
                        incentive_applied=has_overtime,
                        incentive_amount=incentive_amount,
                        incentive_reason=incentive_reason,
                        over_limit_km=Decimal("0"),
                        over_limit_hours=Decimal("0"),
                        shift_start_time="09:30",
                        shift_end_time="18:30",
                        actual_end_time=f"{18 + int(extra_hours)}:{int((extra_hours % 1) * 60):02d}" if has_overtime else "18:30",
                        extra_hours=Decimal(str(extra_hours)),
                        work_type=work_type,
                        status="completed",
                        notes=f"{work_type_base} - {work_type}" if has_overtime else work_type_base
                    )
                    trips.append(trip)
        
        db.add_all(trips)
        await db.commit()
        
        return {
            "message": "Database seeded successfully!",
            "data": {
                "client_id": client.id,
                "employees_created": len(employees),
                "trips_created": len(trips),
                "employees": [
                    {
                        "employee_id": emp[0].employee_id,
                        "name": emp[0].name,
                        "department": emp[0].department,
                        "trips_count": len([t for t in trips if t.employee_id == emp[0].employee_id])
                    }
                    for emp in employees
                ]
            }
        }
    except Exception as e:
        import traceback
        traceback.print_exc()
        print(f"SEEDING ERROR: {e}")
        raise e



@router.post("/reset-and-seed")
async def reset_and_seed(db: AsyncSession = Depends(get_db)):
    """Clear all data and reseed the database"""
    
    from sqlalchemy import delete
    
    # Delete in correct order (foreign key constraints)
    await db.execute(delete(Trip))
    await db.execute(delete(ClientEmployee))
    await db.execute(delete(ClientVendorContract))
    await db.execute(delete(Client))
    await db.commit()
    
    # Now seed fresh data
    return await seed_database(db)
