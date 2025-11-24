-- Add Package and Trip models to complement existing Hybrid model for vendor_id = 4
-- Current: vendor 4 has HYBRID model (id=3)
-- Adding: PACKAGE and TRIP models

-- ==============================
-- 1. PACKAGE MODEL
-- ==============================
INSERT INTO billing_models (vendor_id, model_type, contract_id, effective_date, is_active, is_default)
VALUES (4, 'PACKAGE', 'CON-2024-PKG', NOW(), TRUE, FALSE);

-- Package configuration
INSERT INTO package_configs (
    billing_model_id, 
    monthly_fixed, included_trips, included_km, overage_per_trip, overage_per_km,
    peak_hour_multiplier, weekend_multiplier, night_shift_bonus, holiday_multiplier
)
VALUES (
    currval('billing_models_id_seq'),
    340000.00, 40, 800, 150.00, 12.00, 1.2, 1.5, 50.00, 2.0
);

INSERT INTO billing_caps (billing_model_id, max_trips_per_day, max_km_per_trip, max_hours_per_trip, vehicle_capacity_limit)
VALUES (currval('billing_models_id_seq'), 15, 50, 3, 4);

INSERT INTO incentive_rules (billing_model_id, rule_name, rule_type, parameters, description) VALUES 
    (currval('billing_models_id_seq'), 'Extra Hours Bonus', 'extra_hours', '{"threshold": 10, "rate": 75}', 'Bonus for extra hours'),
    (currval('billing_models_id_seq'), 'Extra KM Bonus', 'extra_km', '{"threshold": 20, "rate": 18}', 'Bonus for extra km'),
    (currval('billing_models_id_seq'), 'Performance Bonus', 'performance', '{"target": 95, "amount": 5000}', 'Monthly performance bonus'),
    (currval('billing_models_id_seq'), 'Loyalty Bonus', 'loyalty', '{"months": 12, "percentage": 0.05}', 'Annual loyalty bonus');

INSERT INTO penalties (billing_model_id, penalty_type, penalty_name, amount, threshold, threshold_unit, description) VALUES
    (currval('billing_models_id_seq'), 'late_pickup', 'Late Pickup Penalty', 100.00, 15, 'minutes', 'Late pickup penalty'),
    (currval('billing_models_id_seq'), 'cancellation', 'Cancellation Penalty', 200.00, 0, NULL, 'Trip cancellation'),
    (currval('billing_models_id_seq'), 'no_show', 'No Show Penalty', 300.00, 0, NULL, 'No show penalty');

-- ==============================
-- 2. TRIP MODEL
-- ==============================
INSERT INTO billing_models (vendor_id, model_type, contract_id, effective_date, is_active, is_default)
VALUES (4, 'TRIP', 'CON-2024-TRIP', NOW(), TRUE, FALSE);

-- Trip configuration
INSERT INTO trip_configs (billing_model_id, per_trip, per_km, per_hour, minimum_fare, peak_hour_multiplier, weekend_multiplier, waiting_charges, cancellation_fee)
VALUES (currval('billing_models_id_seq'), 180.00, 15.00, 50.00, 100.00, 1.3, 1.4, 20.00, 150.00);

INSERT INTO billing_caps (billing_model_id, max_trips_per_day, max_km_per_trip, max_hours_per_trip, vehicle_capacity_limit)
VALUES (currval('billing_models_id_seq'), 20, 60, 4, 4);

INSERT INTO incentive_rules (billing_model_id, rule_name, rule_type, parameters, description) VALUES 
    (currval('billing_models_id_seq'), 'High Volume Bonus', 'extra_trips', '{"threshold": 50, "amount": 3000}', '50+ trips bonus'),
    (currval('billing_models_id_seq'), 'Night Shift Bonus', 'night_hours', '{"threshold": 8, "rate": 100}', 'Night hours bonus'),
    (currval('billing_models_id_seq'), 'Weekend Warrior', 'weekend_trips', '{"threshold": 15, "amount": 2000}', 'Weekend trips bonus');

INSERT INTO penalties (billing_model_id, penalty_type, penalty_name, amount, threshold, threshold_unit, description) VALUES
    (currval('billing_models_id_seq'), 'late_pickup', 'Late Pickup Penalty', 80.00, 10, 'minutes', 'Late pickup'),
    (currval('billing_models_id_seq'), 'cancellation', 'Cancellation Penalty', 150.00, 0, NULL, 'Cancellation');

-- ==============================
-- 3. Update existing HYBRID MODEL (id=3)
-- ==============================
-- Add hybrid config if missing
INSERT INTO hybrid_configs (billing_model_id, base_package, included_trips, additional_per_trip, switch_threshold, hybrid_discount, bulk_trip_discount, per_km)
VALUES (3, 220000.00, 25, 140.00, 25, 0.10, 0.05, 11.00)
ON CONFLICT (billing_model_id) DO UPDATE 
SET base_package = 220000.00, included_trips = 25, additional_per_trip = 140.00;

-- Add caps if missing
INSERT INTO billing_caps (billing_model_id, max_trips_per_day, max_km_per_trip, max_hours_per_trip, vehicle_capacity_limit)
VALUES (3, 18, 55, 3, 4)
ON CONFLICT (billing_model_id) DO UPDATE
SET max_trips_per_day = 18, max_km_per_trip = 55;

-- Update contract_id
UPDATE billing_models SET contract_id = 'CON-2024-HYB' WHERE id = 3;
