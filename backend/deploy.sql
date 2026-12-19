-- Operational database only. Never import the training SQL into this schema.
CREATE DATABASE IF NOT EXISTS student_promotion_deployment CHARACTER SET utf8mb4 COLLATE utf8mb4_unicode_ci;
USE student_promotion_deployment;

CREATE TABLE IF NOT EXISTS users (
  id BIGINT AUTO_INCREMENT PRIMARY KEY,
  username VARCHAR(60) NOT NULL UNIQUE,
  password_hash VARCHAR(255) NOT NULL,
  role ENUM('admin','registrar','lecturer','hod','student') NOT NULL,
  department VARCHAR(100) NOT NULL,
  active BOOLEAN NOT NULL DEFAULT TRUE,
  created_at TIMESTAMP NOT NULL DEFAULT CURRENT_TIMESTAMP
) ENGINE=InnoDB;

CREATE TABLE IF NOT EXISTS students (
  user_id BIGINT PRIMARY KEY,
  reg_no VARCHAR(40) NOT NULL UNIQUE,
  level INT NOT NULL CHECK(level BETWEEN 1 AND 10),
  repeats INT NOT NULL DEFAULT 0 CHECK(repeats >= 0),
  reassessments INT NOT NULL DEFAULT 0 CHECK(reassessments >= 0),
  created_at TIMESTAMP NOT NULL DEFAULT CURRENT_TIMESTAMP,
  CONSTRAINT fk_student_user FOREIGN KEY(user_id) REFERENCES users(id)
) ENGINE=InnoDB;

CREATE TABLE IF NOT EXISTS modules (
  id BIGINT AUTO_INCREMENT PRIMARY KEY,
  code VARCHAR(30) NOT NULL,
  title VARCHAR(150) NOT NULL,
  credits INT NOT NULL CHECK(credits > 0),
  level INT NOT NULL CHECK(level BETWEEN 1 AND 10),
  year VARCHAR(20) NOT NULL,
  semester TINYINT NOT NULL CHECK(semester IN (1,2)),
  core BOOLEAN NOT NULL DEFAULT TRUE,
  department VARCHAR(100) NOT NULL,
  lecturer_id BIGINT NOT NULL,
  active BOOLEAN NOT NULL DEFAULT TRUE,
  created_at TIMESTAMP NOT NULL DEFAULT CURRENT_TIMESTAMP,
  UNIQUE KEY uq_module_code_year_department(code,year,department),
  CONSTRAINT fk_module_lecturer FOREIGN KEY(lecturer_id) REFERENCES users(id)
) ENGINE=InnoDB;

CREATE TABLE IF NOT EXISTS enrollments (
  id BIGINT AUTO_INCREMENT PRIMARY KEY,
  student_id BIGINT NOT NULL,
  module_id BIGINT NOT NULL,
  created_at TIMESTAMP NOT NULL DEFAULT CURRENT_TIMESTAMP,
  UNIQUE KEY uq_student_module(student_id,module_id),
  CONSTRAINT fk_enrollment_student FOREIGN KEY(student_id) REFERENCES students(user_id),
  CONSTRAINT fk_enrollment_module FOREIGN KEY(module_id) REFERENCES modules(id)
) ENGINE=InnoDB;

CREATE TABLE IF NOT EXISTS results (
  id BIGINT AUTO_INCREMENT PRIMARY KEY,
  enrollment_id BIGINT NOT NULL UNIQUE,
  cat DECIMAL(5,2) NULL,
  sa DECIMAL(5,2) NULL,
  status ENUM('REGISTERED','DRAFT','SUBMITTED','FORWARDED') NOT NULL DEFAULT 'REGISTERED',
  return_reason VARCHAR(500) NULL,
  submitted_at DATETIME NULL,
  forwarded_by BIGINT NULL,
  forwarded_at DATETIME NULL,
  updated_at TIMESTAMP NOT NULL DEFAULT CURRENT_TIMESTAMP ON UPDATE CURRENT_TIMESTAMP,
  CONSTRAINT ck_cat_range CHECK(cat IS NULL OR cat BETWEEN 0 AND 40),
  CONSTRAINT ck_sa_range CHECK(sa IS NULL OR sa BETWEEN 0 AND 60),
  CONSTRAINT fk_result_enrollment FOREIGN KEY(enrollment_id) REFERENCES enrollments(id),
  CONSTRAINT fk_result_forwarder FOREIGN KEY(forwarded_by) REFERENCES users(id)
) ENGINE=InnoDB;

CREATE TABLE IF NOT EXISTS attendance_sessions (
  id BIGINT AUTO_INCREMENT PRIMARY KEY,
  module_id BIGINT NOT NULL,
  session_date DATE NOT NULL,
  created_by BIGINT NOT NULL,
  created_at TIMESTAMP NOT NULL DEFAULT CURRENT_TIMESTAMP,
  UNIQUE KEY uq_module_session(module_id,session_date),
  CONSTRAINT fk_attendance_session_module FOREIGN KEY(module_id) REFERENCES modules(id),
  CONSTRAINT fk_attendance_session_user FOREIGN KEY(created_by) REFERENCES users(id)
) ENGINE=InnoDB;

CREATE TABLE IF NOT EXISTS attendance_records (
  id BIGINT AUTO_INCREMENT PRIMARY KEY,
  session_id BIGINT NOT NULL,
  enrollment_id BIGINT NOT NULL,
  status ENUM('PRESENT','ABSENT','LATE') NOT NULL,
  marked_by BIGINT NOT NULL,
  marked_at TIMESTAMP NOT NULL DEFAULT CURRENT_TIMESTAMP ON UPDATE CURRENT_TIMESTAMP,
  UNIQUE KEY uq_session_enrollment(session_id,enrollment_id),
  CONSTRAINT fk_attendance_session FOREIGN KEY(session_id) REFERENCES attendance_sessions(id),
  CONSTRAINT fk_attendance_enrollment FOREIGN KEY(enrollment_id) REFERENCES enrollments(id),
  CONSTRAINT fk_attendance_marker FOREIGN KEY(marked_by) REFERENCES users(id)
) ENGINE=InnoDB;

CREATE TABLE IF NOT EXISTS predictions (
  id BIGINT AUTO_INCREMENT PRIMARY KEY,
  student_id BIGINT NOT NULL,
  model_outcome ENUM('PROMOTED','REPEAT','REVIEW') NOT NULL,
  class_scores JSON NOT NULL,
  input_snapshot JSON NOT NULL,
  input_hash CHAR(64) NOT NULL,
  model_version VARCHAR(80) NOT NULL,
  status ENUM('PENDING','CONFIRMED','RETURNED','PUBLISHED','STALE') NOT NULL DEFAULT 'PENDING',
  run_by BIGINT NOT NULL,
  registrar_confirmed_by BIGINT NULL,
  registrar_confirmed_at DATETIME NULL,
  admin_approved_by BIGINT NULL,
  admin_approved_at DATETIME NULL,
  official_decision ENUM('PROMOTED','REPEAT','REVIEW') NULL,
  review_note VARCHAR(1000) NULL,
  created_at TIMESTAMP NOT NULL DEFAULT CURRENT_TIMESTAMP,
  published_at DATETIME NULL,
  INDEX ix_prediction_student_status(student_id,status),
  CONSTRAINT fk_prediction_student FOREIGN KEY(student_id) REFERENCES students(user_id),
  CONSTRAINT fk_prediction_runner FOREIGN KEY(run_by) REFERENCES users(id),
  CONSTRAINT fk_prediction_registrar FOREIGN KEY(registrar_confirmed_by) REFERENCES users(id),
  CONSTRAINT fk_prediction_admin FOREIGN KEY(admin_approved_by) REFERENCES users(id)
) ENGINE=InnoDB;

CREATE TABLE IF NOT EXISTS audit_logs (
  id BIGINT AUTO_INCREMENT PRIMARY KEY,
  user_id BIGINT NULL,
  action VARCHAR(1000) NOT NULL,
  created_at TIMESTAMP NOT NULL DEFAULT CURRENT_TIMESTAMP,
  INDEX ix_audit_created(created_at),
  CONSTRAINT fk_audit_user FOREIGN KEY(user_id) REFERENCES users(id) ON DELETE SET NULL
) ENGINE=InnoDB;

CREATE TABLE IF NOT EXISTS departments (
  id INT AUTO_INCREMENT PRIMARY KEY,
  name VARCHAR(60) NOT NULL UNIQUE
) ENGINE=InnoDB;
