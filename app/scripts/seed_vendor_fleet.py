"""
Seed script for vendor fleet data
Creates tables and populates with sample data for vendors
"""
import asyncio
from datetime import datetime, timedelta
from decimal import Decimal
from sqlalchemy import text
from app.core.database import get_db_session


# SQL to create tables if they don't exist
CREATE_TABLES_SQL = """
-- Create vehicles table
CREATE TABLE IF NOT EXISTS vehicles (
    id SERIAL PRIMARY KEY,
    vendor_id INTEGER NOT NULL,
    vehicle_number VARCHAR(20) UNIQUE NOT NULL,
    vehicle_type VARCHAR(50) NOT NULL,
    capacity INTEGER DEFAULT 4,
    status VARCHAR(20) DEFAULT 'active',
    rating NUMERIC(3, 2) DEFAULT 0.0,
    total_trips INTEGER DEFAULT 0,
    total_km NUMERIC(10, 2) DEFAULT 0.0,
    created_at TIMESTAMP DEFAULT NOW(),
    updated_at TIMESTAMP DEFAULT NOW()
);

CREATE INDEX IF NOT EXISTS idx_vehicles_vendor ON vehicles(vendor_id);
CREATE INDEX IF NOT EXISTS idx_vehicles_status ON vehicles(status);

-- Create drivers table
CREATE TABLE IF NOT EXISTS drivers (
    id SERIAL PRIMARY KEY,
    vendor_id INTEGER NOT NULL,
    vehicle_id INTEGER REFERENCES vehicles(id),
    name VARCHAR(100) NOT NULL,
    phone VARCHAR(15) NOT NULL,
    license_number VARCHAR(50) UNIQUE,
    status VARCHAR(20) DEFAULT 'active',
    rating NUMERIC(3, 2) DEFAULT 0.0,
    total_trips INTEGER DEFAULT 0,
    total_earnings NUMERIC(12, 2) DEFAULT 0.0,
    created_at TIMESTAMP DEFAULT NOW(),
    updated_at TIMESTAMP DEFAULT NOW()
);

CREATE INDEX IF NOT EXISTS idx_drivers_vendor ON drivers(vendor_id);
CREATE INDEX IF NOT EXISTS idx_drivers_status ON drivers(status);

-- Create trips table (vendor trips)
CREATE TABLE IF NOT EXISTS vendor_trips (
    id SERIAL PRIMARY KEY,
    billing_model_id INTEGER NOT NULL REFERENCES billing_models(id),
    client_id INTEGER NOT NULL,
    vendor_id INTEGER NOT NULL,
    driver_id INTEGER NOT NULL REFERENCES drivers(id),
    vehicle_id INTEGER NOT NULL REFERENCES vehicles(id),
    employee_id INTEGER,
    pickup_location VARCHAR(200) NOT NULL,
    dropoff_location VARCHAR(200) NOT NULL,
    waypoints TEXT,
    distance NUMERIC(10, 2) NOT NULL,
    duration INTEGER NOT NULL,
    trip_date TIMESTAMP NOT NULL,
    trip_time VARCHAR(10),
    calculated_amount NUMERIC(12, 2) NOT NULL,
    base_amount NUMERIC(12, 2) DEFAULT 0.0,
    extra_charges NUMERIC(12, 2) DEFAULT 0.0,
    status VARCHAR(20) DEFAULT 'pending',
    dispute_status VARCHAR(20),
    dispute_reason TEXT,
    started_at TIMESTAMP,
    completed_at TIMESTAMP,
    created_at TIMESTAMP DEFAULT NOW(),
    updated_at TIMESTAMP DEFAULT NOW()
);

CREATE INDEX IF NOT EXISTS idx_trips_vendor ON vendor_trips(vendor_id);
CREATE INDEX IF NOT EXISTS idx_trips_date ON vendor_trips(trip_date);
CREATE INDEX IF NOT EXISTS idx_trips_status ON vendor_trips(status);
"""


async def create_tables(db):
    """Create tables if they don't exist"""
    await db.execute(text(CREATE_TABLES_SQL))
    await db.commit()
    print("✓ Tables created/verified")


async def get_vendor_ids(db):
    """Get vendor user IDs"""
    result = await db.execute(text("""
        SELECT id, email FROM users WHERE role = 'VENDOR' ORDER BY id
    """))
    vendors = result.fetchall()
    return [(v[0], v[1]) for v in vendors]


async def get_client_id(db):
    """Get client user ID"""
    result = await db.execute(text("""
        SELECT id FROM users WHERE role = 'CLIENT' LIMIT 1
    """))
    client = result.fetchone()
    return client[0] if client else None


async def create_billing_models(db, vendors):
    """Create billing models for vendors"""
    billing_types = ['trip', 'package', 'hybrid']
    
    for idx, (vendor_id, email) in enumerate(vendors):
        model_type = billing_types[idx % 3]
        
        # Check if billing model exists
        result = await db.execute(text("""
            SELECT id FROM billing_models WHERE vendor_id = :vendor_id
        """), {"vendor_id": vendor_id})
        existing = result.fetchone()
        
        if not existing:
            result = await db.execute(text("""
                INSERT INTO billing_models (
                    vendor_id, model_type, contract_id, effective_date, 
                    is_active, is_default
                ) VALUES (
                    :vendor_id, :model_type, :contract_id, :effective_date,
                    true, true
                ) RETURNING id
            """), {
                "vendor_id": vendor_id,
                "model_type": model_type,
                "contract_id": f"CNT-{vendor_id}-2024",
                "effective_date": datetime(2024, 1, 1)
            })
            billing_id = result.fetchone()[0]
            print(f"✓ Created {model_type} billing model for vendor {vendor_id}")
        else:
            billing_id = existing[0]
            print(f"✓ Billing model exists for vendor {vendor_id}")
    
    await db.commit()


async def seed_vehicles(db, vendors):
    """Seed vehicles for each vendor"""
    vehicles_data = []
    
    for idx, (vendor_id, email) in enumerate(vendors):
        # 2-3 vehicles per vendor
        num_vehicles = 2 if idx % 2 == 0 else 3
        
        for v in range(num_vehicles):
            vehicle_num = f"KA-{51+idx}-{1000+v}"
            vehicle_type = ['Sedan', 'SUV', 'Hatchback'][v % 3]
            capacity = 4 if vehicle_type == 'Sedan' else (7 if vehicle_type == 'SUV' else 4)
            
            result = await db.execute(text("""
                INSERT INTO vehicles (
                    vendor_id, vehicle_number, vehicle_type, capacity, 
                    status, rating, total_trips
                ) VALUES (
                    :vendor_id, :vehicle_number, :vehicle_type, :capacity,
                    :status, :rating, :total_trips
                ) RETURNING id
            """), {
                "vendor_id": vendor_id,
                "vehicle_number": vehicle_num,
                "vehicle_type": vehicle_type,
                "capacity": capacity,
                "status": 'active' if v < 2 else 'maintenance',
                "rating": round(4.5 + (v * 0.1), 2),
                "total_trips": 100 + (v * 50)
            })
            vehicle_id = result.fetchone()[0]
            vehicles_data.append((vehicle_id, vendor_id))
    
    await db.commit()
    print(f"✓ Created {len(vehicles_data)} vehicles")
    return vehicles_data


async def seed_drivers(db, vendors, vehicles_data):
    """Seed drivers for each vendor"""
    driver_names = [
        "Ramesh Kumar", "Suresh Patel", "Manoj Singh",
        "Rajesh Sharma", "Vijay Kumar", "Anil Verma",
        "Sanjay Gupta", "Amit Singh", "Ravi Kumar"
    ]
    
    drivers_data = []
    
    for idx, (vendor_id, email) in enumerate(vendors):
        # 2 drivers per vendor
        for d in range(2):
            name = driver_names[(idx * 2) + d]
            phone = f"987654{vendor_id}{d}210"
            license = f"DL-{vendor_id}-{d+1}-2020"
            
            # Assign to vehicle
            vendor_vehicles = [v for v in vehicles_data if v[1] == vendor_id]
            vehicle_id = vendor_vehicles[d][0] if d < len(vendor_vehicles) else None
            
            result = await db.execute(text("""
                INSERT INTO drivers (
                    vendor_id, vehicle_id, name, phone, license_number,
                    status, rating, total_trips, total_earnings
                ) VALUES (
                    :vendor_id, :vehicle_id, :name, :phone, :license,
                    :status, :rating, :total_trips, :total_earnings
                ) RETURNING id
            """), {
                "vendor_id": vendor_id,
                "vehicle_id": vehicle_id,
                "name": name,
                "phone": phone,
                "license": license,
                "status": 'active',
                "rating": round(4.6 + (d * 0.1), 2),
                "total_trips": 80 + (d * 40),
                "total_earnings": 2000 + (d * 500)
            })
            driver_id = result.fetchone()[0]
            drivers_data.append((driver_id, vendor_id, vehicle_id))
    
    await db.commit()
    print(f"✓ Created {len(drivers_data)} drivers")
    return drivers_data


async def seed_trips(db, vendors, client_id, drivers_data, vehicles_data):
    """Seed sample trips"""
    locations = [
        ("Electronic City", "Koramangala"),
        ("Whitefield", "MG Road"),
        ("Indiranagar", "Airport"),
        ("BTM Layout", "Jayanagar"),
        ("HSR Layout", "Kormangala"),
    ]
    
    # Get billing models
    billing_models = {}
    for vendor_id, email in vendors:
        result = await db.execute(text("""
            SELECT id FROM billing_models WHERE vendor_id = :vendor_id AND is_active = true
        """), {"vendor_id": vendor_id})
        bm = result.fetchone()
        if bm:
            billing_models[vendor_id] = bm[0]
    
    trips_created = 0
    today = datetime.now()
    
    for vendor_id, email in vendors:
        if vendor_id not in billing_models:
            continue
            
        billing_model_id = billing_models[vendor_id]
        vendor_drivers = [d for d in drivers_data if d[1] == vendor_id]
        vendor_vehicles = [v for v in vehicles_data if v[1] == vendor_id]
        
        # Create 10 trips per vendor over last 7 days
        for t in range(10):
            driver_id, _, vehicle_id = vendor_drivers[t % len(vendor_drivers)]
            pickup, dropoff = locations[t % len(locations)]
            
            trip_date = today - timedelta(days=(t % 7))
            distance = round(10 + (t * 2.5), 2)
            duration = int(30 + (t * 5))
            
            # Simple calculation: base 200 + (distance * 15)
            amount = round(200 + (distance * 15), 2)
            
            status = 'completed' if t < 8 else ('pending' if t == 8 else 'cancelled')
            completed_at = trip_date if status == 'completed' else None
            
            await db.execute(text("""
                INSERT INTO vendor_trips (
                    billing_model_id, client_id, vendor_id, driver_id, vehicle_id,
                    pickup_location, dropoff_location, distance, duration,
                    trip_date, trip_time, calculated_amount, status, completed_at
                ) VALUES (
                    :billing_model_id, :client_id, :vendor_id, :driver_id, :vehicle_id,
                    :pickup, :dropoff, :distance, :duration,
                    :trip_date, :trip_time, :amount, :status, :completed_at
                )
            """), {
                "billing_model_id": billing_model_id,
                "client_id": client_id,
                "vendor_id": vendor_id,
                "driver_id": driver_id,
                "vehicle_id": vehicle_id,
                "pickup": pickup,
                "dropoff": dropoff,
                "distance": distance,
                "duration": duration,
                "trip_date": trip_date,
                "trip_time": f"{9 + (t % 8)}:00 AM",
                "amount": amount,
                "status": status,
                "completed_at": completed_at
            })
            trips_created += 1
    
    await db.commit()
    print(f"✓ Created {trips_created} trips")


async def main():
    """Main seed function"""
    print("=" * 60)
    print("Starting Vendor Fleet Data Seed")
    print("=" * 60)
    
    async for db in get_db_session():
        try:
            # Create tables
            await create_tables(db)
            
            # Get vendors and client
            vendors = await get_vendor_ids(db)
            client_id = await get_client_id(db)
            
            if not vendors:
                print("❌ No vendors found! Please create vendors first.")
                return
            
            if not client_id:
                print("❌ No client found! Please create client first.")
                return
            
            print(f"\nFound {len(vendors)} vendors and 1 client")
            
            # Create billing models
            await create_billing_models(db, vendors)
            
            # Seed data
            vehicles_data = await seed_vehicles(db, vendors)
            drivers_data = await seed_drivers(db, vendors, vehicles_data)
            await seed_trips(db, vendors, client_id, drivers_data, vehicles_data)
            
            print("\n" + "=" * 60)
            print("✅ Vendor fleet data seeded successfully!")
            print("=" * 60)
            
        except Exception as e:
            print(f"❌ Error: {str(e)}")
            import traceback
            traceback.print_exc()
            await db.rollback()
        finally:
            break


if __name__ == "__main__":
    asyncio.run(main())
