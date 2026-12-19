# Deployment database ERD

```mermaid
erDiagram
  USERS ||--o| STUDENTS : "has student profile"
  USERS ||--o{ MODULES : "assigned lecturer"
  STUDENTS ||--o{ ENROLLMENTS : registers
  MODULES ||--o{ ENROLLMENTS : contains
  ENROLLMENTS ||--o| RESULTS : receives
  MODULES ||--o{ ATTENDANCE_SESSIONS : has
  ATTENDANCE_SESSIONS ||--o{ ATTENDANCE_RECORDS : includes
  ENROLLMENTS ||--o{ ATTENDANCE_RECORDS : attendance
  USERS ||--o{ ATTENDANCE_RECORDS : marks
  STUDENTS ||--o{ PREDICTIONS : receives
  USERS ||--o{ PREDICTIONS : runs
  USERS ||--o{ AUDIT_LOGS : generates
```

`results` are linked to the unique student-module `enrollments` row. Attendance is recorded by session date and enrollment, not as a manually typed percentage. The percentage used by the model is calculated from complete attendance records.
