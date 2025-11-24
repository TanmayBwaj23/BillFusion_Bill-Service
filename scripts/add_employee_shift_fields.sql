-- Add shift timing and contact fields to client_employees table
ALTER TABLE client_employees 
ADD COLUMN IF NOT EXISTS shift_start_time VARCHAR(10),
ADD COLUMN IF NOT EXISTS shift_end_time VARCHAR(10),
ADD COLUMN IF NOT EXISTS phone_number VARCHAR(20);

-- Update existing employees with default shift timings (9-6)
UPDATE client_employees 
SET shift_start_time = '09:00', 
    shift_end_time = '18:00' 
WHERE shift_start_time IS NULL;
