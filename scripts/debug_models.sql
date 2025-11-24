TRUNCATE TABLE billing_models CASCADE;
ALTER SEQUENCE billing_models_id_seq RESTART WITH 1;
INSERT INTO billing_models (vendor_id, model_type, is_active, is_default, created_at, updated_at) VALUES
(2, 'TRIP', true, true, NOW(), NOW());
INSERT INTO billing_models (vendor_id, model_type, is_active, is_default, created_at, updated_at) VALUES
(3, 'PACKAGE', true, true, NOW(), NOW());
INSERT INTO billing_models (vendor_id, model_type, is_active, is_default, created_at, updated_at) VALUES
(4, 'HYBRID', true, true, NOW(), NOW());
SELECT * FROM billing_models;
