USE student_promotion_deployment;

CREATE TABLE IF NOT EXISTS attendance_records (
    id INT AUTO_INCREMENT PRIMARY KEY,
    result_id INT NOT NULL,
    session_date DATE NOT NULL,
    status ENUM('PRESENT','ABSENT','LATE') NOT NULL,
    marked_by INT NOT NULL,
    marked_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP ON UPDATE CURRENT_TIMESTAMP,
    UNIQUE KEY unique_student_module_date (result_id, session_date),
    CONSTRAINT fk_attendance_result FOREIGN KEY (result_id) REFERENCES results(id),
    CONSTRAINT fk_attendance_user FOREIGN KEY (marked_by) REFERENCES users(id)
) ENGINE=InnoDB;
