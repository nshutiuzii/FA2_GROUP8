-- ONE-TIME, NON-DESTRUCTIVE upgrade for the earlier project schema.
-- Back up student_promotion_deployment before running this migration.
-- Do not run this after deploying the new deploy.sql schema.
USE student_promotion_deployment;

-- 1) Password column is retained for rollback; application now reads password_hash.
ALTER TABLE users ADD COLUMN password_hash VARCHAR(255) NULL;
UPDATE users SET password_hash=password WHERE password_hash IS NULL;
ALTER TABLE users MODIFY password_hash VARCHAR(255) NOT NULL;
ALTER TABLE users ADD COLUMN created_at TIMESTAMP NOT NULL DEFAULT CURRENT_TIMESTAMP;

-- 2) New module/enrollment relationships. Existing result rows are preserved and linked.
ALTER TABLE students ADD COLUMN created_at TIMESTAMP NOT NULL DEFAULT CURRENT_TIMESTAMP;
ALTER TABLE modules ADD COLUMN active BOOLEAN NOT NULL DEFAULT TRUE;
ALTER TABLE modules ADD COLUMN created_at TIMESTAMP NOT NULL DEFAULT CURRENT_TIMESTAMP;
CREATE TABLE enrollments (
  id INT AUTO_INCREMENT PRIMARY KEY,
  student_id INT NOT NULL,
  module_id INT NOT NULL,
  created_at TIMESTAMP NOT NULL DEFAULT CURRENT_TIMESTAMP,
  UNIQUE KEY uq_student_module(student_id,module_id),
  CONSTRAINT fk_enrollment_student FOREIGN KEY(student_id) REFERENCES students(user_id),
  CONSTRAINT fk_enrollment_module FOREIGN KEY(module_id) REFERENCES modules(id)
) ENGINE=InnoDB;
INSERT INTO enrollments(student_id,module_id)
SELECT student_id,module_id FROM results
ON DUPLICATE KEY UPDATE module_id=VALUES(module_id);
ALTER TABLE results ADD COLUMN enrollment_id INT NULL;
UPDATE results r JOIN enrollments e ON e.student_id=r.student_id AND e.module_id=r.module_id
SET r.enrollment_id=e.id;
ALTER TABLE results MODIFY enrollment_id INT NOT NULL;
ALTER TABLE results ADD UNIQUE KEY uq_result_enrollment(enrollment_id);
ALTER TABLE results ADD CONSTRAINT fk_result_enrollment FOREIGN KEY(enrollment_id) REFERENCES enrollments(id);
ALTER TABLE results ADD COLUMN return_reason VARCHAR(500) NULL;
ALTER TABLE results ADD COLUMN submitted_at DATETIME NULL;
ALTER TABLE results ADD COLUMN forwarded_by INT NULL;
ALTER TABLE results ADD COLUMN forwarded_at DATETIME NULL;
ALTER TABLE results ADD COLUMN updated_at TIMESTAMP NOT NULL DEFAULT CURRENT_TIMESTAMP ON UPDATE CURRENT_TIMESTAMP;

-- 3) Lecturer attendance history.
CREATE TABLE attendance_sessions (
  id INT AUTO_INCREMENT PRIMARY KEY,
  module_id INT NOT NULL,
  session_date DATE NOT NULL,
  created_by INT NOT NULL,
  created_at TIMESTAMP NOT NULL DEFAULT CURRENT_TIMESTAMP,
  UNIQUE KEY uq_module_session(module_id,session_date),
  CONSTRAINT fk_attendance_session_module FOREIGN KEY(module_id) REFERENCES modules(id),
  CONSTRAINT fk_attendance_session_user FOREIGN KEY(created_by) REFERENCES users(id)
) ENGINE=InnoDB;
CREATE TABLE attendance_records (
  id INT AUTO_INCREMENT PRIMARY KEY,
  session_id INT NOT NULL,
  enrollment_id INT NOT NULL,
  status ENUM('PRESENT','ABSENT','LATE') NOT NULL,
  marked_by INT NOT NULL,
  marked_at TIMESTAMP NOT NULL DEFAULT CURRENT_TIMESTAMP ON UPDATE CURRENT_TIMESTAMP,
  UNIQUE KEY uq_session_enrollment(session_id,enrollment_id),
  CONSTRAINT fk_attendance_session FOREIGN KEY(session_id) REFERENCES attendance_sessions(id),
  CONSTRAINT fk_attendance_enrollment FOREIGN KEY(enrollment_id) REFERENCES enrollments(id),
  CONSTRAINT fk_attendance_marker FOREIGN KEY(marked_by) REFERENCES users(id)
) ENGINE=InnoDB;

-- 4) Extend existing prediction history. Keep original columns for audit/rollback.
ALTER TABLE predictions ADD COLUMN model_outcome ENUM('PROMOTED','REPEAT','REVIEW') NULL;
ALTER TABLE predictions ADD COLUMN class_scores JSON NULL;
ALTER TABLE predictions ADD COLUMN input_snapshot JSON NULL;
ALTER TABLE predictions ADD COLUMN input_hash CHAR(64) NULL;
ALTER TABLE predictions ADD COLUMN model_version VARCHAR(80) NULL;
ALTER TABLE predictions ADD COLUMN run_by INT NULL;
ALTER TABLE predictions ADD COLUMN registrar_confirmed_by INT NULL;
ALTER TABLE predictions ADD COLUMN registrar_confirmed_at DATETIME NULL;
ALTER TABLE predictions ADD COLUMN admin_approved_by INT NULL;
ALTER TABLE predictions ADD COLUMN admin_approved_at DATETIME NULL;
ALTER TABLE predictions ADD COLUMN official_decision ENUM('PROMOTED','REPEAT','REVIEW') NULL;
ALTER TABLE predictions ADD COLUMN review_note VARCHAR(1000) NULL;
ALTER TABLE predictions ADD COLUMN created_at TIMESTAMP NULL DEFAULT CURRENT_TIMESTAMP;
ALTER TABLE predictions ADD COLUMN published_at DATETIME NULL;
UPDATE predictions p
LEFT JOIN users u ON u.role='admin'
SET p.model_outcome=CASE WHEN p.outcome IN ('PROMOTED','REPEAT','REVIEW') THEN p.outcome ELSE 'REVIEW' END,
    p.class_scores=JSON_OBJECT('legacy_scores',COALESCE(p.scores,'')),
    p.input_snapshot=JSON_OBJECT('legacy_snapshot',COALESCE(p.snapshot,'')),
    p.input_hash=COALESCE(p.hash,REPEAT('0',64)),
    p.model_version=COALESCE(p.version,'legacy'),
    p.run_by=COALESCE(u.id,(SELECT MIN(id) FROM users)),
    p.registrar_confirmed_by=p.confirmed_by,
    p.registrar_confirmed_at=p.confirmed_at,
    p.admin_approved_by=p.approved_by,
    p.admin_approved_at=p.approved_at,
    p.official_decision=CASE WHEN p.decision IN ('PROMOTED','REPEAT','REVIEW') THEN p.decision ELSE NULL END,
    p.review_note=p.note,
    p.published_at=CASE WHEN p.status='PUBLISHED' THEN p.created ELSE NULL END;
-- Old pending/confirmed recommendations were produced before the new snapshot contract.
UPDATE predictions SET status='STALE' WHERE status IN ('PENDING','CONFIRMED');
ALTER TABLE predictions MODIFY model_outcome ENUM('PROMOTED','REPEAT','REVIEW') NOT NULL;
ALTER TABLE predictions MODIFY class_scores JSON NOT NULL;
ALTER TABLE predictions MODIFY input_snapshot JSON NOT NULL;
ALTER TABLE predictions MODIFY input_hash CHAR(64) NOT NULL;
ALTER TABLE predictions MODIFY model_version VARCHAR(80) NOT NULL;
ALTER TABLE predictions MODIFY run_by INT NOT NULL;
ALTER TABLE predictions ADD CONSTRAINT fk_prediction_runner FOREIGN KEY(run_by) REFERENCES users(id);
ALTER TABLE predictions ADD CONSTRAINT fk_prediction_registrar FOREIGN KEY(registrar_confirmed_by) REFERENCES users(id);
ALTER TABLE predictions ADD CONSTRAINT fk_prediction_admin FOREIGN KEY(admin_approved_by) REFERENCES users(id);

-- 5) Keep the previous audit timestamp and add the new application timestamp.
ALTER TABLE audit_logs ADD COLUMN created_at TIMESTAMP NULL;
UPDATE audit_logs SET created_at=at WHERE created_at IS NULL;
ALTER TABLE audit_logs MODIFY created_at TIMESTAMP NOT NULL DEFAULT CURRENT_TIMESTAMP;

-- 6) Add lookup indexes without deleting existing rows.
CREATE INDEX ix_enrollment_student ON enrollments(student_id);
CREATE INDEX ix_enrollment_module ON enrollments(module_id);
CREATE INDEX ix_prediction_student_status ON predictions(student_id,status);
