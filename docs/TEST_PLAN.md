# Acceptance and negative test checklist

Record the date, tester, screenshot/video evidence and outcome for every test. Do not mark a test as passed until it has been run against the local MySQL deployment.

| ID | Test | Expected result |
|---|---|---|
| DB-01 | Import supplied SQL into training DB | Raw source tables exist and are not modified by the app. |
| DB-02 | Initialize deployment DB | Separate operational schema exists; no training database is used by Flask. |
| AUTH-01 | Sign in with each of five roles | Correct role and role-specific navigation appear. |
| AUTH-02 | Lecturer posts to HoD module-create route | HTTP 403. |
| AUTH-03 | Student posts to mark-entry route | HTTP 403. |
| AUTH-04 | HoD accesses another department's mark | Record not returned / operation rejected. |
| AUTH-05 | Lecturer accesses another lecturer's result ID | Operation rejected. |
| REG-01 | Student registers eligible module | One enrollment and one REGISTERED result are created. |
| REG-02 | Student registers same module twice | Unique constraint rejects duplicate. |
| MARK-01 | Lecturer saves CAT 0–40 and SA 0–60 | DRAFT saved. |
| MARK-02 | CAT >40 or SA >60 | Validation rejects values. |
| MARK-03 | Lecturer submits DRAFT | SUBMITTED; editing endpoint rejects further edits. |
| HOD-01 | HoD forwards submitted mark | FORWARDED and visible to Registrar and Admin. |
| HOD-02 | HoD forwards DRAFT | Rejected. |
| HOD-03 | HoD returns with reason | DRAFT reopened; reason stored; prediction invalidated. |
| ATT-01 | Lecturer records Present/Absent/Late for each enrolled student/date | Unique attendance records saved; attendance percentage calculated. |
| ATT-02 | Attendance session or student entry missing | Prediction blocked with a meaningful reason. |
| ML-01 | Predict student with DRAFT/SUBMITTED marks | NOT_SCORED; no prediction row created. |
| ML-02 | Predict student missing either semester average or attendance | NOT_SCORED; no recommendation. |
| ML-03 | Predict single student and batch | Per-student outcome or NOT_SCORED reason. |
| ML-04 | Model file missing or feature schema wrong | Clear error; no fabricated prediction. |
| GOV-01 | Admin attempts approval before Registrar confirmation | Rejected by backend. |
| GOV-02 | Registrar confirms current prediction with note | Status CONFIRMED and confirmer/timestamp stored. |
| GOV-03 | Admin approves without justification | Rejected. |
| GOV-04 | Admin approves confirmed prediction | Status PUBLISHED; official decision and approver stored. |
| PRIV-01 | Student views before publication | Holding message only; no marks or internal prediction. |
| PRIV-02 | Student requests another student's data | No access. |
| INV-01 | Change mark/attendance/registration/history after prediction | Prior pending/confirmed/published result marked STALE. |
| AUD-01 | Perform role actions | Actor and action appear in audit log. |
