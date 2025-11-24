INSERT INTO billing_models (vendor_id, model_type, is_active, is_default, created_at, updated_at) VALUES
(2, 'trip', true, true, NOW(), NOW());
SELECT * FROM billing_models;
