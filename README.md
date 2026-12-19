# Student Automatic Promotion — ML Decision Support and Five-Role Web Application

This project implements the assignment workflow. It produces **recommendations**, not automatic academic decisions.

## Included

- `data/student_promotion_LO2_mysql_localhost.sql`: supplied training dataset (import this unchanged).
- `ml/train.ipynb`: VS Code/Jupyter notebook for profiling, cleaning, quarantine, feature engineering, four supervised models, grouped CV, hold-out evaluation, model export and new examples.
- `ml/train_model.py`: repeatable command-line training alternative.
- `backend/deploy.sql`: separate operational MySQL schema.
- `backend/app.py`: Flask API with backend RBAC, CSRF, password hashing, audit logs, role-specific actions and prediction governance.
- `frontend/`: React/Vite responsive dashboards.
- `docs/ERD.md`: deployment database relationship diagram.

## 1. Important database separation

You must have two independent MySQL databases:

1. Training: `student_promotion_lo2_lab` — imported supplied raw dataset; notebook reads from it and writes only derived clean/quarantine tables.
2. Deployment: `student_promotion_deployment` — operational users, students, modules, enrollments, marks, attendance, predictions and audit logs.

Never use the training database for live marks, passwords, attendance or official decisions. Do not replace the supplied training dataset with generated data.

## 2. Import the supplied training database

Open MySQL Workbench or the MySQL command line and import:

```bash
mysql -u root -p < data/student_promotion_LO2_mysql_localhost.sql
```

The SQL file creates/imports the training schema. Verify:

```sql
SHOW DATABASES;
USE student_promotion_lo2_lab;
SHOW TABLES;
SELECT COUNT(*) FROM student_year_raw;
SELECT COUNT(*) FROM module_result_raw;
```

## 3. Create the operational database

For a brand-new deployment database:

```bash
mysql -u root -p < backend/deploy.sql
```

For an existing database created by the earlier version of this project, take a backup and run the one-time non-destructive migration instead:

```bash
mysqldump -u root -p student_promotion_deployment > deployment_backup_before_upgrade.sql
mysql -u root -p student_promotion_deployment < backend/migrations/001_upgrade_legacy_deployment.sql
```

**Do not run both `deploy.sql` and the legacy migration on the same existing schema.** The migration is intended only for the earlier schema with `users.password`, `results.student_id/module_id` and the earlier `predictions` columns.

If upgrading a database affected by the earlier bug that changed published decisions to `STALE`, run the guarded repair once after backing up the database:

```powershell
mysqldump -u root -p student_promotion_deployment > deployment_backup_before_publication_repair.sql
mysql -u root -p student_promotion_deployment < backend/migrations/004_restore_published_decisions.sql
```

The repair restores only stale rows that retain a Registrar confirmation, Administrator approval, official decision and publication timestamp.

## 4. Backend setup (Windows PowerShell)

```powershell
cd backend
py -3.11 -m venv .venv
.venv\Scripts\Activate.ps1
python -m pip install --upgrade pip
pip install -r requirements.txt
Copy-Item .env.example .env
```

Edit `backend/.env` with your MySQL credentials. Keep `DB_NAME=student_promotion_deployment` and `TRAIN_DB_NAME=student_promotion_lo2_lab`. Set a long random `SECRET_KEY`. Never commit `.env`.

Create the first administrator account:

```powershell
python create_admin.py
```

During bootstrap, the department entered for the first Administrator is also added to the deployment database, so the first staff account forms have a valid department available. The Administrator then creates Registrar, HoD and Lecturer staff accounts, assigning each to an existing department. The Registrar creates student accounts in their assigned department. There is intentionally no public self-sign-up; account creation is restricted to these authorized roles.

## 5. Train and export the ML model

Open the project in VS Code. Select the interpreter `backend/.venv`. Install/enable the VS Code Jupyter extension, open `ml/train.ipynb`, select that Python kernel, and run all cells.

The notebook connects to `TRAIN_DB_NAME` on localhost. It leaves `student_year_raw` and `module_result_raw` unchanged and writes derived tables `student_year_clean` and `student_year_quarantine`. It exports the complete fitted pipeline to `backend/model.joblib` and metadata to `backend/model_metadata.json`.

The notebook requires enough distinct student IDs for grouped hold-out and grouped cross-validation. Review its data-quality/quarantine outputs before interpreting metrics. Do not load model files from untrusted sources.

## 6. Run the application

Terminal 1:

```powershell
cd backend
.\.venv\Scripts\python.exe app.py
```

Terminal 2:

```powershell
cd frontend
npm install
npm run dev
```

Open `http://localhost:5173`. The Vite development server proxies `/api` to Flask at `http://127.0.0.1:5000`.

## 6A. Production server (Windows and deployment)

The Flask message `WARNING: This is a development server` appears only when you start the app with `python app.py`. It is not a login error. Do not use that command for a public deployment. Install the production WSGI server included in `requirements.txt` and run:

```powershell
cd backend
.venv\Scripts\Activate.ps1
pip install -r requirements.txt
waitress-serve --listen=0.0.0.0:5000 wsgi:app
```

A `backend/wsgi.py` entry point is included. Set a long, random `SECRET_KEY` in `backend/.env` and keep it unchanged between restarts. For a public HTTPS deployment set `COOKIE_SECURE=1`; keep it `0` only for local HTTP testing. Put the app behind an HTTPS reverse proxy or platform load balancer. Deploy the built React frontend (`npm run build`) on the same site/origin as the API, or configure a same-origin reverse proxy from `/api` to the Waitress backend. Do not expose the Flask development server to the internet.

For local development, run the backend with `.\.venv\Scripts\python.exe app.py` and Vite as described above. This ensures the backend uses the pinned model dependencies; the development-server warning is expected.

## 7. Role permissions and complete workflow

| Role | Responsibilities |
|---|---|
| System Administrator | Create/deactivate staff accounts; view audit logs and HoD-forwarded marks; run single/batch predictions; approve and publish only Registrar-confirmed decisions. |
| Registrar | Create student accounts; review validated semester summaries and repeat/reassessment history; view HoD-forwarded CAT/SA marks; run single/batch predictions or review Admin-run predictions; confirm or return recommendations with verification evidence. Cannot approve or publish. |
| HoD | Create/manage departmental modules; assign department lecturers; verify submitted marks; forward to both Registrar and Administrator or return with a reason. Cannot approve predictions. |
| Lecturer | View only assigned modules and registered students; save CAT 0–40 and SA 0–60 drafts; submit to HoD; record Present/Absent/Late attendance per date. Cannot create modules or edit submitted marks. |
| Student | Register eligible modules once; view own registrations; see marks and final official decision only after Registrar confirmation and Administrator approval/publication. |

The Registrar overview places the prediction review queue first, followed by HoD-forwarded marks, and includes a batch-prediction action; per-student prediction actions remain on the Students page. Unrun rows show Run prediction; after a successful run, pending rows show Confirm recommendation and Return recommendation, both requiring verification evidence. The Students table shows semester averages only when all required marks and attendance pass validation, and otherwise displays the exact readiness blocker. Each prediction row shows the student's registration number and the saved CAT, SA, final mark, mark status and attendance for every module in that prediction before confirmation. The Administrator overview places prediction and approval actions first, followed by HoD-forwarded marks; the separate Students page lists every registered student with registration number, level, verified repeats/reassessments, department, and individual or batch prediction actions. The Admin approval form initially selects the model recommendation as the official decision, which the Administrator may change before publishing. Login and account forms provide an accessible show/hide password control. New student accounts default to zero repeats and reassessments; the Registrar records verified prior history from official records, and those counts are not inferred from current marks. Approval is available only for Registrar-confirmed predictions. Both staff dashboards display active model governance metadata and a `Model Version` column in prediction tables. Pending and confirmed predictions become `STALE` if their model version or source marks, registrations or attendance no longer match; already published official decisions remain `PUBLISHED` and show a freshness warning to staff instead. Students never receive model metadata, model outcomes or class scores; before publication, My Results shows registered-module mark status and why a result is pending. After publication, it opens first and shows only the student's own official decision and reason plus detailed module marks/attendance. These tables are paginated. Registrar, Administrator and Student dashboards refresh automatically every 30 seconds.

### Required state flow

`REGISTERED → DRAFT → SUBMITTED → FORWARDED → PENDING prediction → CONFIRMED by Registrar → PUBLISHED by Administrator`

HoD can return `SUBMITTED` marks to `DRAFT` with a reason. The lecturer can then correct and resubmit. Mark, attendance, history or registration changes invalidate pending/confirmed predictions. The Administrator backend endpoint independently rejects any approval that lacks Registrar confirmation; hiding a button is not the security control.

### Attendance

When a lecturer saves CAT/SA marks as a draft, they must also choose the attendance date and `PRESENT`, `ABSENT` or `LATE` status for that registered student. The mark and attendance entry are saved in one database transaction. Submission to the HoD is blocked until attendance exists for that student and module. The separate Attendance page remains available to record or update a complete module roster for a date. A module/date is one attendance session. A prediction is blocked if there are no attendance sessions or any applicable attendance entries are missing; the readiness message identifies the module and session date for missing entries. Present and Late count as attended for the percentage; Absent does not. The percentage is computed from recorded sessions, never manually invented by the model.

## 8. Security and operational notes

- Every route enforces role authorization in the backend.
- Passwords are stored as scrypt hashes; CSRF tokens are required for POST actions.
- Session cookies are HttpOnly and SameSite=Lax. Set `COOKIE_SECURE=1` behind HTTPS in production.
- SQL values use parameterized queries. Database credentials and the Flask secret belong in `.env` only.
- Only trusted locally generated `model.joblib` files and matching `model_metadata.json` sidecars should be loaded because joblib uses Python serialization. The metadata version, algorithm, evaluation date, feature schema and test metrics are checked against the artifact at startup.
- Model scores are advisory and may not be calibrated probabilities. Official promotion rules and appeals remain human/institutional decisions.
- For production deployment, add HTTPS, rate limiting, account lockout, backups, formal retention policy and independent security review.

## 9. Manual acceptance test sequence

1. Sign in as HoD; create a module and assign an active Lecturer in the same department.
2. Sign in as Registrar; create a student. Sign in as Student; register the eligible module once. Attempt duplicate registration and confirm it is rejected.
3. Sign in as Lecturer; enter valid CAT/SA, save draft, record attendance, submit. Attempt to edit submitted marks and confirm rejection.
4. Sign in as HoD; forward the submitted mark. Also test returning a submitted mark with a reason.
5. Sign in as Registrar and Admin; confirm the forwarded marks are visible. Attempt prediction before every required module/semester/attendance entry is complete and confirm NOT_SCORED with a reason.
6. After complete data is present, run a single and batch prediction. Confirm every student appears with their latest state, scores render as indicators rather than raw JSON, and NOT_SCORED cases include a reason.
7. Sign in as Administrator and attempt approval before Registrar confirmation; it must be rejected by the backend.
8. Sign in as Registrar; confirm one pending prediction with a verification note.
9. Sign in as Administrator; approve PROMOTED, REPEAT or REVIEW with a regulation/decision justification.
10. Sign in as Student; verify only own published recommendation, marks, attendance and official decision details are visible after publication. Before publication, verify the holding message only.
11. Attempt cross-department HoD access, another lecturer's roster, another student's data and a wrong-role API action; each must be blocked.
12. Review audit logs and demonstrate stale prediction invalidation after changing marks or attendance.

## 10. Limitations to verify before submission

The database schema and backend implement the workflow contract, but the final assignment evidence must be produced on your local MySQL dataset and machine. Run the notebook to generate current metrics and the model artifact. Test the exact local MySQL version, frontend build and all role transitions before recording screenshots/video. Do not report unexecuted metrics or claim a test passed until you have run it.
