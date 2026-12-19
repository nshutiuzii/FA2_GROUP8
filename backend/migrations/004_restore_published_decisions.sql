-- Restore decisions that were officially published but incorrectly marked STALE
-- by earlier input-change invalidation. The approval audit fields are required
-- so unapproved stale predictions are never promoted to published results.
USE student_promotion_deployment;

UPDATE predictions
SET status='PUBLISHED'
WHERE status='STALE'
  AND official_decision IS NOT NULL
  AND registrar_confirmed_by IS NOT NULL
  AND admin_approved_by IS NOT NULL
  AND admin_approved_at IS NOT NULL
  AND published_at IS NOT NULL;
