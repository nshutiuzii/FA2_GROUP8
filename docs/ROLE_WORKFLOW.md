# Role and approval workflow

## Account ownership

Every user account has exactly one assigned role in `users.role`: `admin`, `registrar`, `hod`, `lecturer` or `student`. This does **not** mean every account is an Administrator. The backend verifies the role on every protected endpoint. Admin creates staff accounts; Registrar creates student accounts.

## Lecturer attendance and marks

- HoD creates modules and assigns an active Lecturer from the same department.
- Students register for eligible modules. The `enrollments` unique key prevents duplicate registration.
- Lecturer sees only their assigned modules and enrolled students.
- Lecturer records attendance by session date for each student: Present, Absent or Late. Re-marking the same student in the same module/date updates that record rather than duplicating it.
- Lecturer saves CAT (0–40) and SA (0–60) as DRAFT, then submits. Submitted marks are locked until HoD returns them.

## Approval state machine

```mermaid
flowchart TD
 A[Student registers module] --> B[Lecturer records attendance and marks]
 B --> C[Lecturer submits marks]
 C --> D{HoD verifies}
 D -->|Return with reason| B
 D -->|Forward| E[Registrar and Admin can view forwarded marks]
 E --> F[Registrar or Admin runs ML prediction]
 F --> G[Pending advisory prediction]
 G --> H{Registrar review}
 H -->|Return| I[Returned; no publication]
 H -->|Confirm| J[Registrar-confirmed]
 J --> K{Administrator decision + justification}
 K -->|Return| G
 K -->|Approve| L[Published official outcome]
 L --> M[Student sees own published marks and decision]
```

The backend `/predictions/approve` route independently enforces `status='CONFIRMED'` and a non-null Registrar confirmer. Administrator cannot bypass that gate, even by manually posting a request.
