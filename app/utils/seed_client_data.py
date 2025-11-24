"""
Update seed_data.py to include Client, Employee, and Trip data
"""
import asyncio
from datetime import datetime, timedelta, date
from decimal import Decimal
import sys
import os
import random

# Add parent directory to path
sys.path.insert(0, os.path.abspath(os.path.join(os.path.dirname(__file__), '../..')))

from sqlalchemy.ext.asyncio import AsyncSession
from app.core.database import AsyncSessionLocal, engine, Base
from app.models.billing_models import (
    BillingModel, BillingModelType, PackageConfig, TripConfig, HybridConfig,
    IncentiveRule, SurgeRule, Penalty, BillingCap, BillingSuggestion,
    BillingSuggestionStatus, PayoutHistory, PayoutStatus
)
from app.models.client_models import Client, ClientVendorContract, ClientEmployee, Trip


async def create_tables():
    """Create all database tables"""
    async with engine.begin() as conn:
        await conn.run_sync(Base.metadata.create_all)
    print("✓ Database tables created/verified")


async def seed_clients(db: AsyncSession):
    """Seed client organizations"""
    print("\n🏢 Creating Clients...")
    
    client = Client(
        name="TechCorp Industries",
        organization_code="TECH001",
        contact_email="billing@techcorp.com",
        contact_phone="+91-80-12345678",
        address="Electronic City Phase 1, Bangalore, Karnataka - 560100",
        is_active=True
    )
    db.add(client)
    await db.commit()
    await db.refresh(client)
    
    print(f"✓ Created client: {client.name} (ID: {client.id})")
    return client.id


async def seed_employees(db: AsyncSession, client_id: int):
    """Seed employees for client"""
    print(f"\n👥 Creating Employees for Client {client_id}...")
    
    employees = [
        ClientEmployee(
            client_id=client_id,
            employee_id="EMP001",
            name="John Doe",
            email="john.doe@techcorp.com",
            department="Engineering",
            is_active=True
        ),
        ClientEmployee(
            client_id=client_id,
            employee_id="EMP002",
            name="Jane Smith",
            email="jane.smith@techcorp.com",
            department="Marketing",
            is_active=True
        ),
        ClientEmployee(
            client_id=client_id,
            employee_id="EMP003",
            name="Mike Johnson",
            email="mike.johnson@techcorp.com",
            department="Sales",
            is_active=True
        )
    ]
    
    db.add_all(employees)
    await db.commit()
    
    print(f"✓ Created {len(employees)} employees")
    return [e.employee_id for e in employees]


async def seed_trips(db: AsyncSession, client_id: int, employee_ids: list):
    """Seed trip data for employees"""
    print(f"\n🚗 Creating Trip History...")
    
    trips = []
    vendors = [1, 2, 3]  # Assuming vendors exist
    trip_types = ["Morning Commute", "Evening Return", "Early Morning"]
    
    # Generate trips for the last 30 days
    for day_offset in range(30):
        trip_date = date.today() - timedelta(days=day_offset)
        
        # Skip weekends for some realism
        if trip_date.weekday() >= 5 and random.random() > 0.3:
            continue
        
        # Each employee gets 1-2 trips per day
        for employee_id in employee_ids:
            num_trips = random.choice([1, 2])
            
            for trip_num in range(num_trips):
                vendor_id = random.choice(vendors)
                is_morning = trip_num == 0
                
                # Morning trip
                if is_morning:
                    pickup_loc = "Electronic City Phase 1"
                    drop_loc = "Koramangala Office"
                    pickup_time = f"0{random.randint(7, 9)}:{random.randint(0, 5)}0"
                    trip_type = "Morning Commute"
                else:
                    pickup_loc = "Koramangala Office"
                    drop_loc = "Electronic City Phase 1"
                    pickup_time = f"{random.randint(18, 20)}:{random.randint(0, 5)}0"
                    trip_type = "Evening Return"
                
                # Calculate trip details
                distance = round(random.uniform(14.5, 16.5), 2)
                duration = random.randint(35, 60)
                base_cost = Decimal(str(random.randint(150, 250)))
                extra_cost = Decimal(str(random.randint(0, 100)))
                
                # Work details
                shift_start = "09:30"
                shift_end = "18:30"
                
                # Randomly assign overtime
                has_overtime =random.random() > 0.7
                if has_overtime:
                    actual_end = f"{random.randint(19, 21)}:{random.randint(0, 5)}0"
                    extra_hours = round(random.uniform(1.0, 3.5), 2)
                    work_type = random.choice(["Client Meeting", "Project Deadline", "Team Collaboration"])
                    incentive_applied = True
                    incentive_amount = Decimal(str(round(extra_hours * 50 + random.randint(20, 50), 2)))
                else:
                    actual_end = shift_end
                    extra_hours = 0
                    work_type = "Regular"
                    incentive_applied = False
                    incentive_amount = Decimal("0")
                
                trip = Trip(
                    client_id=client_id,
                    vendor_id=vendor_id,
                    employee_id=employee_id,
                    billing_model_id=vendor_id,  # Simplified mapping
                    trip_date=trip_date,
                    pickup_time=pickup_time,
                    drop_time=f"{int(pickup_time.split(':')[0]) + 1}:{pickup_time.split(':')[1]}",
                    pickup_location=pickup_loc,
                    drop_location=drop_loc,
                    distance_km=Decimal(str(distance)),
                    duration_minutes=duration,
                    base_cost=base_cost,
                    extra_cost=extra_cost,
                    total_cost=base_cost + extra_cost + incentive_amount,
                    trip_type="package_included" if not incentive_applied else "incentive_applied",
                    billing_model_type="Package",
                    incentive_applied=incentive_applied,
                    incentive_amount=incentive_amount,
                    incentive_reason=work_type if incentive_applied else None,
                    over_limit_km=Decimal("0"),
                    over_limit_hours=Decimal("0"),
                    shift_start_time=shift_start,
                    shift_end_time=shift_end,
                    actual_end_time=actual_end,
                    extra_hours=Decimal(str(extra_hours)),
                    work_type=work_type,
                    status="completed",
                    notes=f"Trip via vendor {vendor_id}" + (f" - {work_type}" if has_overtime else "")
                )
                trips.append(trip)
    
    db.add_all(trips)
    await db.commit()
    
    print(f"✓ Created {len(trips)} trip records")
    return len(trips)


async def seed_vendor_contracts(db: AsyncSession, client_id: int):
    """Seed client-vendor contracts"""
    print(f"\n📝 Creating Vendor Contracts...")
    
    contracts = [
        ClientVendorContract(
            client_id=client_id,
            vendor_id=1,
            contract_start_date=date(2024, 1, 1),
            contract_end_date=date(2025, 12, 31),
            monthly_budget=Decimal("400000.00"),
            status="active",
            notes="Package model - 40 trips included per month"
        ),
        ClientVendorContract(
            client_id=client_id,
            vendor_id=2,
            contract_start_date=date(2024, 2, 1),
            contract_end_date=date(2025, 12, 31),
            monthly_budget=Decimal("300000.00"),
            status="active",
            notes="Trip model - pay per trip"
        ),
        ClientVendorContract(
            client_id=client_id,
            vendor_id=3,
            contract_start_date=date(2024, 3, 1),
            contract_end_date=date(2025, 12, 31),
            monthly_budget=Decimal("350000.00"),
            status="active",
            notes="Hybrid model - base package + additional trips"
        )
    ]
    
    db.add_all(contracts)
    await db.commit()
    
    print(f"✓ Created {len(contracts)} vendor contracts")


# (Keep all existing seed functions from the original file)
# ... [Include all the seed_package_model, seed_trip_model, etc. functions here]


async def seed_all_data():
    """Seed all mock data including clients, employees, and trips"""
    print("🌱 Starting Database Seeding Process...\n")
    print("=" * 60)
    
    # Create tables
    await create_tables()
    
    # Create session
    async with AsyncSessionLocal() as db:
        # Seed clients and employees
        client_id = await seed_clients(db)
        employee_ids = await seed_employees(db, client_id)
        await seed_vendor_contracts(db, client_id)
        
        # Seed trips
        trips_count = await seed_trips(db, client_id, employee_ids)
        
        # Seed billing models (keep existing code)
        # package_model_id = await seed_package_model(db, vendor_id=1)
        # ... etc
    
    print("\n" + "=" * 60)
    print("✅ Database seeding completed successfully!")
    print(f"\nCreated:")
    print(f"  • 1 Client Organization")
    print(f"  • 3 Employees")
    print(f"  • 3 Vendor Contracts")
    print(f"  • {trips_count} Trip Records")
    print("\n🎉 Ready to test Employee Dashboard!")


if __name__ == "__main__":
    asyncio.run(seed_all_data())
