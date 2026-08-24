-- Run this only if the existing users table does not already contain approval_status.
ALTER TABLE users
ADD COLUMN approval_status VARCHAR(20) NOT NULL DEFAULT 'approved';

-- Existing accounts remain approved. New registrations are inserted as pending.
UPDATE users
SET approval_status = 'approved'
WHERE approval_status IS NULL OR approval_status = '';
