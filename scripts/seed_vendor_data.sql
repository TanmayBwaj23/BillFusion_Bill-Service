-- Vendor Fleet Data - Database Setup and Seed Script
-- Run this SQL in your PostgreSQL database

-- ====================================
-- 0. CLEANUP
-- ====================================
TRUNCATE TABLE vendor_trips CASCADE;
TRUNCATE TABLE drivers CASCADE;
TRUNCATE TABLE vehicles CASCADE;
TRUNCATE TABLE billing_models CASCADE;
ALTER SEQUENCE vehicles_id_seq RESTART WITH 1;
ALTER SEQUENCE drivers_id_seq RESTART WITH 1;
ALTER SEQUENCE vendor_trips_id_seq RESTART WITH 1;
ALTER SEQUENCE billing_models_id_seq RESTART WITH 1;

-- ====================================
-- 1. CREATE TABLES
-- ====================================

-- Vehicles table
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

-- Drivers table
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

-- Vendor trips table
CREATE TABLE IF NOT EXISTS vendor_trips (
    id SERIAL PRIMARY KEY,
    billing_model_id INTEGER,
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

-- ====================================
-- 2. GET VENDOR IDs
-- ====================================
-- First, let's see the vendor user IDs
-- SELECT id, email, name FROM users WHERE role = 'VENDOR';

-- ====================================
-- 3. SEED DATA
-- ====================================
-- Update the vendor_id values below with actual IDs from your users table

-- VEHICLES (for 3 vendors)
-- Vendor 1: Swift Logistics
INSERT INTO vehicles (vendor_id, vehicle_number, vehicle_type, capacity, status, rating, total_trips) VALUES
(2, 'KA-51-1000', 'Sedan', 4, 'active', 4.7, 150),
(2, 'KA-51-1001', 'SUV', 7, 'active', 4.5, 120),
(2, 'KA-51-1002', 'Sedan', 4, 'maintenance', 4.6, 90);

-- Vendor 2: Metro Transport  
INSERT INTO vehicles (vendor_id, vehicle_number, vehicle_type, capacity, status, rating, total_trips) VALUES
(3, 'KA-52-2000', 'Sedan', 4, 'active', 4.8, 180),
(3, 'KA-52-2001', 'Hatchback', 4, 'active', 4.4, 100);

-- Vendor 3: City Cabs
INSERT INTO vehicles (vendor_id, vehicle_number, vehicle_type, capacity, status, rating, total_trips) VALUES
(4, 'KA-53-3000', 'SUV', 7, 'active', 4.6, 140),
(4, 'KA-53-3001', 'Sedan', 4, 'active', 4.7, 110),
(4, 'KA-53-3002', 'Sedan', 4, 'active', 4.5, 95);

-- DRIVERS
-- Vendor 1 drivers
INSERT INTO drivers (vendor_id, vehicle_id, name, phone, license_number, status, rating, total_trips, total_earnings) VALUES
(2, 1, 'Ramesh Kumar', '9876543210', 'DL-2-1-2020', 'active', 4.7, 150, 45000),
(2, 2, 'Suresh Patel', '9876543211', 'DL-2-2-2020', 'active', 4.5, 120, 38000);

-- Vendor 2 drivers
INSERT INTO drivers (vendor_id, vehicle_id, name, phone, license_number, status, rating, total_trips, total_earnings) VALUES
(3, 4, 'Manoj Singh', '9876543212', 'DL-3-1-2020', 'active', 4.8, 180, 52000),
(3, 5, 'Rajesh Sharma', '9876543213', 'DL-3-2-2020', 'active', 4.4, 100, 28000);

-- Vendor 3 drivers
INSERT INTO drivers (vendor_id, vehicle_id, name, phone, license_number, status, rating, total_trips, total_earnings) VALUES
(4, 6, 'Vijay Kumar', '9876543214', 'DL-4-1-2020', 'active', 4.6, 140, 42000),
(4, 7, 'Anil Verma', '9876543215', 'DL-4-2-2020', 'active', 4.7, 110, 35000);

-- BILLING MODELS
-- Vendor 1: Trip Model
INSERT INTO billing_models (vendor_id, model_type, is_active, is_default, effective_date, created_at, updated_at) VALUES
(2, 'TRIP', true, true, NOW(), NOW(), NOW());

-- Vendor 2: Package Model
INSERT INTO billing_models (vendor_id, model_type, is_active, is_default, effective_date, created_at, updated_at) VALUES
(3, 'PACKAGE', true, true, NOW(), NOW(), NOW());

-- Vendor 3: Hybrid Model
INSERT INTO billing_models (vendor_id, model_type, is_active, is_default, effective_date, created_at, updated_at) VALUES
(4, 'HYBRID', true, true, NOW(), NOW(), NOW());

-- TRIPS (Sample trips for each vendor)
-- Vendor 1 trips (client_id = 1)
INSERT INTO vendor_trips (billing_model_id, client_id, vendor_id, driver_id, vehicle_id, pickup_location, dropoff_location, distance, duration, trip_date, trip_time, calculated_amount, status, completed_at) VALUES
(1, 1, 2, 1, 1, 'Electronic City', 'Koramangala', 15.2, 45, NOW() - INTERVAL '2 hours', '09:15 AM', 285, 'completed', NOW() - INTERVAL '1 hour'),
(1, 1, 2, 2, 2, 'Whitefield', 'MG Road', 22.8, 65, NOW() - INTERVAL '3 hours', '08:30 AM', 420, 'completed', NOW() - INTERVAL '2 hours'),
(1, 1, 2, 1, 1, 'Indiranagar', 'Airport', 28.5, 75, NOW() - INTERVAL '1 hour', '11:00 AM', 525, 'completed', NOW() - INTERVAL '30 minutes'),
(1, 1, 2, 2, 2, 'BTM Layout', 'Jayanagar', 8.5, 25, NOW(), '12:30 PM', 180, 'pending', NULL),
(1, 1, 2, 1, 1, 'HSR Layout', 'Koramangala', 6.2, 20, NOW() - INTERVAL '30 minutes', '12:00 PM', 150, 'completed', NOW() - INTERVAL '15 minutes');

-- Vendor 2 trips
INSERT INTO vendor_trips (billing_model_id, client_id, vendor_id, driver_id, vehicle_id, pickup_location, dropoff_location, distance, duration, trip_date, trip_time, calculated_amount, status, completed_at) VALUES
(2, 1, 3, 3, 4, 'JP Nagar', 'Electronic City', 18.7, 52, NOW() - INTERVAL '4 hours', '07:45 AM', 350, 'completed', NOW() - INTERVAL '3 hours'),
(2, 1, 3, 4, 5, 'Marathahalli', 'Brigade Road', 16.3, 48, NOW() - INTERVAL '2 hours', '10:15 AM', 310, 'completed', NOW() - INTERVAL '1 hour'),
(2, 1, 3, 3, 4, 'Hebbal', 'MG Road', 12.5, 35, NOW(), '12:45 PM', 245, 'pending', NULL);

-- Vendor 3 trips
INSERT INTO vendor_trips (billing_model_id, client_id, vendor_id, driver_id, vehicle_id, pickup_location, dropoff_location, distance, duration, trip_date, trip_time, calculated_amount, status, completed_at) VALUES
(3, 1, 4, 5, 6, 'Bannerghatta Road', 'HSR Layout', 11.2, 30, NOW() - INTERVAL '3 hours', '08:00 AM', 220, 'completed', NOW() - INTERVAL '2 hours'),
(3, 1, 4, 6, 7, 'Koramangala', 'Whitefield', 24.5, 70, NOW() - INTERVAL '1 hour', '11:30 AM', 475, 'completed', NOW() - INTERVAL '30 minutes'),
(3, 1, 4, 5, 6, 'MG Road', 'Airport', 32.0, 85, NOW(), '01:00 PM', 620, 'pending', NULL);

-- ====================================
-- 4. VERIFY DATA
-- ====================================
-- Check if data was inserted correctly:
-- SELECT COUNT(*) FROM vehicles;
-- SELECT COUNT(*) FROM drivers;
-- SELECT COUNT(*) FROM vendor_trips;

-- Check vendor-specific data:
-- SELECT v.*, d.name as driver_name FROM vehicles v LEFT JOIN drivers d ON d.vehicle_id = v.id WHERE v.vendor_id = 2;
-- SELECT * FROM vendor_trips WHERE vendor_id = 2 AND trip_date::date = CURRENT_DATE;
