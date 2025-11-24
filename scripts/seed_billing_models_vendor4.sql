-- Seed all 3 billing models for vendor_id = 4 (admin@swiftlogistics.com)

-- Clean up existing billing models for vendor 4
DELETE FROM package_configs WHERE billing_model_id IN (SELECT id FROM billing_models WHERE vendor_id = 4);
DELETE FROM trip_configs WHERE billing_model_id IN (SELECT id FROM billing_models WHERE vendor_id = 4);
DELETE FROM hybrid_configs WHERE billing_model_id IN (SELECT id FROM billing_models WHERE vendor_id = 4);
DELETE FROM incentive_rules WHERE billing_model_id IN (SELECT id FROM billing_models WHERE vendor_id = 4);
DELETE FROM surge_rules WHERE billing_model_id IN (SELECT id FROM billing_models WHERE vendor_id = 4);
DELETE FROM penalties WHERE billing_model_id IN (SELECT id FROM billing_models WHERE vendor_id = 4);
DELETE FROM billing_caps WHERE billing_model_id IN (SELECT id FROM billing_models WHERE vendor_id = 4);
DELETE FROM billing_models WHERE vendor_id = 4;

-- ALTER SEQUENCE to restart IDs if needed
ALTER SEQUENCE billing_models_id_seq RESTART WITH 1;

-- ==============================
-- 1. PACKAGE MODEL
-- ==============================
INSERT INTO billing_models (vendor_id, model_type, contract_id, effective_date, is_active, is_default)
VALUES (4, 'PACKAGE', 'CON-2024-001-PKG', NOW(), TRUE, TRUE);

-- Get the package model ID
INSERT INTO package_configs (
    billing_model_id, 
    monthly_fixed, 
    included_trips, 
    included_km, 
    overage_per_trip, 
    overage_per_km,
    peak_hour_multiplier,
    weekend_multiplier,
    night_shift_bonus,
    holiday_multiplier
)
VALUES (
    (SELECT id FROM billing_models WHERE vendor_id = 4 AND model_type = 'PACKAGE'),
    340000.00,  -- Monthly fixed cost
    40,         -- Included trips
    800,        -- Included km
    150.00,     -- Overage per trip
    12.00,      -- Overage per km
    1.2,        -- Peak hour multiplier
    1.5,        -- Weekend multiplier
    50.00,      -- Night shift bonus
    2.0         -- Holiday multiplier
);

-- Add caps for package model
INSERT INTO billing_caps (
    billing_model_id,
    max_trips_per_day,
    max_km_per_trip,
    max_hours_per_trip,
    vehicle_capacity_limit
)
VALUES (
    (SELECT id FROM billing_models WHERE vendor_id = 4 AND model_type = 'PACKAGE'),
    15,  -- Max trips per day
    50,  -- Max km per trip 
    3,   -- Max hours per trip
    4    -- Vehicle capacity limit
);

-- Add incentive rules for package model
INSERT INTO incentive_rules (billing_model_id, rule_name, rule_type, parameters, description)
VALUES 
    ((SELECT id FROM billing_models WHERE vendor_id = 4 AND model_type = 'PACKAGE'),
     'Extra Hours Bonus', 'extra_hours', '{"threshold": 10, "rate": 75}', 'Bonus for working extra hours beyond threshold'),
    ((SELECT id FROM billing_models WHERE vendor_id = 4 AND model_type = 'PACKAGE'),
     'Extra KM Bonus', 'extra_km', '{"threshold": 20, "rate": 18}', 'Bonus for extra kilometers beyond threshold'),
    ((SELECT id FROM billing_models WHERE vendor_id = 4 AND model_type = 'PACKAGE'),
     'Performance Bonus', 'performance', '{"target": 95, "amount": 5000}', 'Monthly bonus for maintaining 95%+ performance'),
    ((SELECT id FROM billing_models WHERE vendor_id = 4 AND model_type = 'PACKAGE'),
     'Loyalty Bonus', 'loyalty', '{"months": 12, "percentage": 0.05}', '5% bonus after 12 months of service');

-- Add penalties for package model
INSERT INTO penalties (billing_model_id, penalty_type, penalty_name, amount, threshold, threshold_unit, description)
VALUES
    ((SELECT id FROM billing_models WHERE vendor_id = 4 AND model_type = 'PACKAGE'),
     'late_pickup', 'Late Pickup Penalty', 100.00, 15, 'minutes', 'Penalty for picking up passenger more than 15 minutes late'),
    ((SELECT id FROM billing_models WHERE vendor_id = 4 AND model_type = 'PACKAGE'),
     'cancellation', 'Trip Cancellation Penalty', 200.00, 0, NULL, 'Penalty for cancelling an accepted trip'),
    ((SELECT id FROM billing_models WHERE vendor_id = 4 AND model_type = 'PACKAGE'),
     'no_show', 'No Show Penalty', 300.00, 0, NULL, 'Penalty for not showing up to assigned trip');

-- ==============================
-- 2. TRIP MODEL
-- ==============================
INSERT INTO billing_models (vendor_id, model_type, contract_id, effective_date, is_active, is_default)
VALUES (4, 'TRIP', 'CON-2024-001-TRIP', NOW(), TRUE, FALSE);

-- Trip config (per-trip rates, NO monthly fixed)
INSERT INTO trip_configs (
    billing_model_id,
    per_trip,
    per_km,
    per_hour,
    minimum_fare,
    peak_hour_multiplier,
    weekend_multiplier,
    waiting_charges,
    cancellation_fee
)
VALUES (
    (SELECT id FROM billing_models WHERE vendor_id = 4 AND model_type = 'TRIP'),
    180.00,  -- Base rate per trip
    15.00,   -- Rate per km
    50.00,   -- Rate per hour
    100.00,  -- Minimum fare
    1.3,     -- Peak hour multiplier
    1.4,     -- Weekend multiplier
    20.00,   -- Waiting charges per minute
    150.00   -- Cancellation fee
);

-- Caps for trip model
INSERT INTO billing_caps (
    billing_model_id,
    max_trips_per_day,
    max_km_per_trip,
    max_hours_per_trip,
    vehicle_capacity_limit
)
VALUES (
    (SELECT id FROM billing_models WHERE vendor_id = 4 AND model_type = 'TRIP'),
    20,  -- Higher trip limit for trip model
    60,
    4,
    4
);

-- Incentives for trip model
INSERT INTO incentive_rules (billing_model_id, rule_name, rule_type, parameters, description)
VALUES 
    ((SELECT id FROM billing_models WHERE vendor_id = 4 AND model_type = 'TRIP'),
     'High Volume Bonus', 'extra_trips', '{"threshold": 50, "amount": 3000}', 'Bonus for completing 50+ trips per month'),
    ((SELECT id FROM billing_models WHERE vendor_id = 4 AND model_type = 'TRIP'),
     'Night Shift Bonus', 'night_hours', '{"threshold": 8, "rate": 100}', 'Bonus for night hours worked'),
    ((SELECT id FROM billing_models WHERE vendor_id = 4 AND model_type = 'TRIP'),
     'Weekend Warrior', 'weekend_trips', '{"threshold": 15, "amount": 2000}', 'Bonus for completing 15+ weekend trips');

-- Penalties for trip model
INSERT INTO penalties (billing_model_id, penalty_type, penalty_name, amount, threshold, threshold_unit, description)
VALUES
    ((SELECT id FROM billing_models WHERE vendor_id = 4 AND model_type = 'TRIP'),
     'late_pickup', 'Late Pickup Penalty', 80.00, 10, 'minutes', 'Penalty for late pickup'),
    ((SELECT id FROM billing_models WHERE vendor_id = 4 AND model_type = 'TRIP'),
     'cancellation', 'Trip Cancellation Penalty', 150.00, 0, NULL, 'Cancellation penalty');

-- ==============================
-- 3. HYBRID MODEL
-- ============================== 
INSERT INTO billing_models (vendor_id, model_type, contract_id, effective_date, is_active, is_default)
VALUES (4, 'HYBRID', 'CON-2024-001-HYB', NOW(), TRUE, FALSE);

-- Hybrid config (base package + per-trip rates)
INSERT INTO hybrid_configs (
    billing_model_id,
    base_package,
    included_trips,
    additional_per_trip,
    switch_threshold,  
    hybrid_discount,
    bulk_trip_discount,
    per_km
)
VALUES (
    (SELECT id FROM billing_models WHERE vendor_id = 4 AND model_type = 'HYBRID'),
    220000.00,  -- Base package (lower than full package)
    25,         -- Included trips (fewer than package)
    140.00,     -- Additional per trip after included
    25,         -- After 25 trips, trip pricing kicks in
    0.10,       -- 10% discount on overage compared to pure trip model
    0.05,       -- 5% bulk discount for high volume
    11.00       -- Per km rate
);

-- Caps for hybrid model
INSERT INTO billing_caps (
    billing_model_id,
    max_trips_per_day,
    max_km_per_trip,
    max_hours_per_trip,
    vehicle_capacity_limit
)
VALUES (
    (SELECT id FROM billing_models WHERE vendor_id = 4 AND model_type = 'HYBRID'),
    18,
    55,
    3,
    4
);

-- Incentives for hybrid model
INSERT INTO incentive_rules (billing_model_id, rule_name, rule_type, parameters, description)
VALUES 
    ((SELECT id FROM billing_models WHERE vendor_id = 4 AND model_type = 'HYBRID'),
     'Balanced Performance', 'performance', '{"target": 90, "amount": 3500}', 'Bonus for 90%+ performance'),
    ((SELECT id FROM billing_models WHERE vendor_id = 4 AND model_type = 'HYBRID'),
     'Volume Tier Bonus', 'extra_trips', '{"tier1": 35, "tier1_amount": 1500, "tier2": 50, "tier2_amount": 3000}', 'Tiered bonus for trip volume'),
    ((SELECT id FROM billing_models WHERE vendor_id = 4 AND model_type = 'HYBRID'),
     'Loyalty Bonus', 'loyalty', '{"months": 6, "percentage": 0.03}', '3% bonus after 6 months');

-- Penalties for hybrid model  
INSERT INTO penalties (billing_model_id, penalty_type, penalty_name, amount, threshold, threshold_unit, description)
VALUES
    ((SELECT id FROM billing_models WHERE vendor_id = 4 AND model_type = 'HYBRID'),
     'late_pickup', 'Late Pickup Penalty', 90.00, 12, 'minutes', 'Penalty for late pickup'),
    ((SELECT id FROM billing_models WHERE vendor_id = 4 AND model_type = 'HYBRID'),
     'cancellation', 'Trip Cancellation Penalty', 175.00, 0, NULL, 'Cancellation penalty'),
    ((SELECT id FROM billing_models WHERE vendor_id = 4 AND model_type = 'HYBRID'),
     'no_show', 'No Show Penalty', 250.00, 0, NULL, 'No show penalty');
