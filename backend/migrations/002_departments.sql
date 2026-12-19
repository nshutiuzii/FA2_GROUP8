-- Adds a managed list of departments for the Administrator.
-- Users and modules keep their existing ``department`` text column.
-- This table provides the authoritative options so the Administrator can create
-- many departments.
USE student_promotion_deployment;

CREATE TABLE IF NOT EXISTS departments (
  id INT AUTO_INCREMENT PRIMARY KEY,
  name VARCHAR(60) NOT NULL UNIQUE
) ENGINE=InnoDB;

-- Seed with every department already referenced by staff accounts or modules.
INSERT IGNORE INTO departments(name)
  SELECT DISTINCT department FROM users WHERE department IS NOT NULL AND department <> '';

INSERT IGNORE INTO departments(name)
  SELECT DISTINCT department FROM modules WHERE department IS NOT NULL AND department <> '';
