-- Removes the legacy results.student_id and results.module_id columns together
-- with their foreign keys and indexes. Results are now linked to students and
-- modules through results.enrollment_id -> enrollments.
--
-- The old NOT NULL student_id column had no value supplied by the application
-- when a student registered for a module, so it defaulted to 0 and MySQL raised
-- error 1452 (results_ibfk_1 foreign key failure) on insert. Running this once
-- makes student module registration succeed.
USE student_promotion_deployment;

ALTER TABLE results DROP FOREIGN KEY results_ibfk_1;
ALTER TABLE results DROP FOREIGN KEY results_ibfk_2;
ALTER TABLE results DROP INDEX student_id;
ALTER TABLE results DROP COLUMN student_id;
ALTER TABLE results DROP COLUMN module_id;
