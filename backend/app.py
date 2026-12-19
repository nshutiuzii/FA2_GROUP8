"""Student Promotion Decision Support API.

Operational database is always DB_NAME (default student_promotion_deployment).
The training database is never queried by this application.
"""
from __future__ import annotations
import os, json, hashlib, secrets, logging, re
from datetime import date
from functools import lru_cache, wraps
from pathlib import Path

import joblib
import numpy as np
import pandas as pd
import pymysql
from dotenv import load_dotenv
from flask import Flask, request, session, jsonify, abort
from werkzeug.security import check_password_hash, generate_password_hash
from werkzeug.exceptions import HTTPException

BASE = Path(__file__).resolve().parent
load_dotenv(BASE / ".env")
FEATURES = ["semester_1_avg", "semester_2_avg", "attendance", "registered_modules", "passed_modules", "failed_modules", "registered_credits", "earned_credits", "core_modules_failed", "reassessment_modules", "previous_repeats", "pass_rate", "credit_rate", "semester_change"]
ROLES = {"admin", "registrar", "lecturer", "hod", "student"}
MODEL_PATH = BASE / os.getenv("MODEL_FILE", "model.joblib")
MODEL_METADATA_PATH = BASE / os.getenv("MODEL_METADATA_FILE", "model_metadata.json")

app = Flask(__name__)
app.secret_key = os.getenv("SECRET_KEY") or secrets.token_hex(32)
if not os.getenv("SECRET_KEY"):
    app.logger.warning("SECRET_KEY is not set. Sessions will be invalidated whenever the server restarts. Set SECRET_KEY in backend/.env.")
app.config.update(SESSION_COOKIE_HTTPONLY=True, SESSION_COOKIE_SAMESITE="Lax", SESSION_COOKIE_SECURE=os.getenv("COOKIE_SECURE", "0") == "1", PERMANENT_SESSION_LIFETIME=1800, MAX_CONTENT_LENGTH=2 * 1024 * 1024)
app.json.sort_keys = False
logging.basicConfig(level=os.getenv("LOG_LEVEL", "INFO"))


def connect():
    db = os.getenv("DB_NAME", "student_promotion_deployment")
    if db == os.getenv("TRAIN_DB_NAME", "student_promotion_lo2_lab"):
        raise RuntimeError("Deployment DB must be different from the training DB")
    return pymysql.connect(host=os.getenv("DB_HOST", "127.0.0.1"), port=int(os.getenv("DB_PORT", "3306")), user=os.getenv("DB_USER", "root"), password=os.getenv("DB_PASSWORD", ""), database=db, charset="utf8mb4", cursorclass=pymysql.cursors.DictCursor, autocommit=False)


def query(sql, args=(), one=False):
    with connect() as conn:
        with conn.cursor() as cur:
            cur.execute(sql, args)
            rows = cur.fetchall() if cur.description else []
        conn.commit()
    return (rows[0] if rows else None) if one else rows


def execute(sql, args=()):
    with connect() as conn:
        with conn.cursor() as cur:
            cur.execute(sql, args)
            result = cur.lastrowid
        conn.commit()
    return result


def transaction(work):
    with connect() as conn:
        try:
            with conn.cursor() as cur:
                result = work(cur)
            conn.commit()
            return result
        except Exception:
            conn.rollback()
            raise


def audit(user_id, action):
    execute("INSERT INTO audit_logs(user_id, action) VALUES(%s,%s)", (user_id, str(action)[:500]))


def current_user():
    if not session.get("uid"):
        return None
    return query("SELECT id,username,role,department,active FROM users WHERE id=%s AND active=1", (session["uid"],), one=True)


def require(*allowed):
    def deco(fn):
        @wraps(fn)
        def wrapped(*args, **kwargs):
            u = current_user()
            if not u:
                abort(401)
            if u["role"] not in allowed:
                abort(403)
            return fn(u, *args, **kwargs)
        return wrapped
    return deco


def csrf_check():
    """Protect state-changing requests, but never block the login endpoint.

    The browser does not have an authenticated session before login. Therefore
    both login URL forms are exempt. Every other POST must send the token
    returned by GET /me, either as form field ``csrf`` or X-CSRF-Token header.
    """
    if request.method != "POST":
        return

    # Endpoint check is the most reliable when a proxy adds/removes /api.
    # Path checks also protect login if routing is changed by a deployment.
    if request.endpoint == "login" or request.path.rstrip("/") in {"/login", "/api/login"}:
        return

    expected = session.get("csrf")
    supplied = request.headers.get("X-CSRF-Token") or request.form.get("csrf")
    if not expected or not supplied:
        abort(400, description="Missing or expired security token. Refresh the page and sign in again.")
    if not secrets.compare_digest(str(expected), str(supplied)):
        abort(400, description="Security token does not match this session. Refresh the page and try again.")


@app.before_request
def before():
    # Ensure GET /me can always provide a token before the user signs in.
    if not session.get("csrf"):
        session["csrf"] = secrets.token_urlsafe(32)
    csrf_check()


@app.after_request
def no_cache_auth_responses(response):
    if request.path.rstrip("/") in {"/me", "/login", "/api/login", "/logout"}:
        response.headers["Cache-Control"] = "no-store"
        response.headers["Pragma"] = "no-cache"
    return response


@app.errorhandler(Exception)
def handle_error(exc):
    if isinstance(exc, HTTPException):
        return jsonify(ok=False, msg=exc.description or exc.name), exc.code
    app.logger.exception("Unhandled request error")
    return jsonify(ok=False, msg="Unexpected server error. Check backend logs."), 500


def required(form, key):
    value = (form.get(key) or "").strip()
    if not value:
        raise ValueError(f"{key.replace('_',' ').title()} is required")
    return value


def as_int(form, key, minimum=None, maximum=None):
    try: value = int(required(form, key))
    except (TypeError, ValueError): raise ValueError(f"{key.replace('_',' ').title()} must be a whole number")
    if minimum is not None and value < minimum or maximum is not None and value > maximum:
        raise ValueError(f"{key.replace('_',' ').title()} must be between {minimum} and {maximum}")
    return value


def password_hash(password):
    if len(password) < 10 or not any(c.isupper() for c in password) or not any(c.islower() for c in password) or not any(c.isdigit() for c in password):
        raise ValueError("Password must have at least 10 characters, uppercase, lowercase and a number")
    return generate_password_hash(password, method="scrypt")


def action(path, *roles):
    def deco(fn):
        @app.post(path)
        @require(*roles)
        @wraps(fn)
        def wrapped(u):
            try:
                result = fn(u, request.form)
                audit(u["id"], f"{path}: {dict((k,v) for k,v in request.form.items() if k not in ('csrf','password'))}")
                if isinstance(result, dict) and result.get("ok") is False:
                    return jsonify(ok=False, msg=result["msg"])
                return jsonify(ok=True, msg=result or "Saved successfully")
            except (ValueError, KeyError, pymysql.MySQLError) as exc:
                return jsonify(ok=False, msg=str(exc)), 400
        return wrapped
    return deco


def form(path, label, fields=(), hidden=None, options=None, values=None, defaults=None):
    return {"path": path, "label": label, "fields": list(fields), "hidden": hidden or {}, "options": options or {}, "values": values, "defaults": defaults or {}}


def department_names():
    return [x["name"] for x in query("SELECT name FROM departments ORDER BY name")]


def validate_department(name):
    if name not in department_names():
        raise ValueError("Choose an existing department. Add the department before creating or assigning accounts.")
    return name


def mark_rows(where_sql="", args=()):
    sql = """SELECT r.id, s.reg_no, m.code AS module_code, m.title AS module_title,
        r.cat, r.sa, (r.cat+r.sa) AS final_mark,
        r.status, r.return_reason
        FROM results r JOIN enrollments e ON e.id=r.enrollment_id
        JOIN students s ON s.user_id=e.student_id JOIN modules m ON m.id=e.module_id """ + where_sql + " ORDER BY m.code,s.reg_no"
    return query(sql, args)


def attendance_percent(student_id):
    rows = query("""SELECT e.module_id,m.code,COUNT(ss.id) AS total_sessions,COUNT(ar.id) AS marked,
        SUM(CASE WHEN ar.status IN ('PRESENT','LATE') THEN 1 ELSE 0 END) AS attended,
        GROUP_CONCAT(CASE WHEN ss.id IS NOT NULL AND ar.id IS NULL
            THEN CONCAT(m.code,' on ',ss.session_date) END
            ORDER BY ss.session_date SEPARATOR ', ') AS missing_entries
        FROM enrollments e JOIN modules m ON m.id=e.module_id
        LEFT JOIN attendance_sessions ss ON ss.module_id=e.module_id
        LEFT JOIN attendance_records ar ON ar.session_id=ss.id AND ar.enrollment_id=e.id
        WHERE e.student_id=%s GROUP BY e.module_id,m.code""", (student_id,))
    if not rows:
        raise ValueError("Attendance is missing: student has no registered modules")
    total = sum(int(r["total_sessions"] or 0) for r in rows)
    if total == 0:
        raise ValueError("Attendance has not been recorded yet: the lecturer must record attendance sessions for this student's modules")
    missing_modules = [r["code"] for r in rows if int(r["total_sessions"] or 0) == 0]
    if missing_modules:
        raise ValueError("Attendance sessions are missing for modules: " + ", ".join(missing_modules))
    incomplete = sum(int(r["total_sessions"] or 0) - int(r["marked"] or 0) for r in rows)
    if incomplete:
        entry = "entry" if incomplete == 1 else "entries"
        verb = "is" if incomplete == 1 else "are"
        details = "; ".join(r["missing_entries"] for r in rows if r.get("missing_entries"))
        detail_text = f": {details}" if details else ""
        raise ValueError(f"Attendance is incomplete: {incomplete} attendance {entry} {verb} missing{detail_text}")
    attended = sum(int(r["attended"] or 0) for r in rows)
    return round(100.0 * attended / total, 2)


def student_features(student_id):
    student = query("""SELECT s.*,u.department FROM students s JOIN users u ON u.id=s.user_id WHERE s.user_id=%s""", (student_id,), one=True)
    if not student:
        raise ValueError("Student record not found")
    modules = query("""SELECT m.id,m.code,m.credits,m.semester,m.core,m.year,r.id result_id,
        r.cat,r.sa,r.status,(r.cat+r.sa) final_mark
        FROM enrollments e JOIN modules m ON m.id=e.module_id
        LEFT JOIN results r ON r.enrollment_id=e.id
        WHERE e.student_id=%s AND m.level=%s ORDER BY m.year,m.semester,m.code""", (student_id, student["level"]))
    if not modules:
        raise ValueError("Student has no registered modules")
    # Current curriculum core modules must all be registered.
    years = sorted({m["year"] for m in modules})
    year = years[-1]
    missing_core = query("""SELECT code FROM modules WHERE department=%s AND level=%s AND year=%s AND core=1
        AND id NOT IN (SELECT module_id FROM enrollments WHERE student_id=%s)""", (student["department"], student["level"], year, student_id))
    if missing_core:
        raise ValueError("Compulsory modules not registered: " + ", ".join(x["code"] for x in missing_core))
    for m in modules:
        if m["credits"] is None or int(m["credits"]) <= 0:
            raise ValueError(f"Invalid credits for {m['code']}")
        if m["result_id"] is None or m["cat"] is None or m["sa"] is None:
            raise ValueError(f"Marks missing for {m['code']}")
        if not (0 <= float(m["cat"]) <= 40 and 0 <= float(m["sa"]) <= 60):
            raise ValueError(f"Invalid CAT/SA range for {m['code']}")
        if m["status"] != "FORWARDED":
            raise ValueError(f"{m['code']} marks are not HoD-forwarded (status: {m['status']})")
        if abs(float(m["final_mark"]) - (float(m["cat"])+float(m["sa"]))) > 0.001:
            raise ValueError(f"Final mark mismatch for {m['code']}")
    avg = {}
    for sem in (1, 2):
        vals = [float(m["final_mark"]) for m in modules if int(m["semester"]) == sem]
        if not vals:
            raise ValueError(f"Semester {sem} average is missing: no registered level-{student['level']} module in semester {sem}. The HoD must create a semester-{sem} module and the student must register for it")
        avg[sem] = float(np.mean(vals))
    attendance = attendance_percent(student_id)
    attendance_rows = query("""SELECT m.id module_id,m.code,ss.session_date,ar.status
        FROM enrollments e JOIN modules m ON m.id=e.module_id
        JOIN attendance_sessions ss ON ss.module_id=e.module_id
        JOIN attendance_records ar ON ar.session_id=ss.id AND ar.enrollment_id=e.id
        WHERE e.student_id=%s ORDER BY m.id,ss.session_date""", (student_id,))
    passed = [m for m in modules if float(m["final_mark"]) >= 50]
    reg_credits = sum(int(m["credits"]) for m in modules)
    if reg_credits <= 0:
        raise ValueError("Registered credits must be greater than zero")
    earned_credits = sum(int(m["credits"]) for m in passed)
    values = {
        "semester_1_avg": avg[1], "semester_2_avg": avg[2], "attendance": attendance,
        "registered_modules": len(modules), "passed_modules": len(passed), "failed_modules": len(modules)-len(passed),
        "registered_credits": reg_credits, "earned_credits": earned_credits,
        "core_modules_failed": sum(1 for m in modules if m["core"] and float(m["final_mark"]) < 50),
        "reassessment_modules": int(student["reassessments"]), "previous_repeats": int(student["repeats"]),
        "pass_rate": len(passed)/len(modules), "credit_rate": earned_credits/reg_credits,
        "semester_change": avg[2]-avg[1]
    }
    # Missing features are kept as NaN for the model to impute, but stored/hashed as null
    # so the JSON snapshot stays valid.
    safe = {k: (None if not np.isfinite(float(v)) else float(v)) for k, v in values.items()}
    source = {"reg_no": student["reg_no"], "level": student["level"], "department": student["department"], "academic_year": year}
    snapshot = {"student_id": student_id, "source": source, "features": safe,
                "marks": [{"module_id":m["id"],"cat":float(m["cat"]),"sa":float(m["sa"]),"status":m["status"]} for m in modules],
                "attendance_records": [{"module_id":a["module_id"],"session_date":str(a["session_date"]),"status":a["status"]} for a in attendance_rows]}
    raw = json.dumps(snapshot, sort_keys=True, default=str)
    return values, snapshot, hashlib.sha256(raw.encode()).hexdigest()


def student_semester_summary(student_id):
    try:
        features, _, _ = student_features(student_id)
    except ValueError as exc:
        return {
            "readiness": "Blocked: " + str(exc),
            "semester_1_average": None,
            "semester_2_average": None,
            "semester_summary_status": "BLOCKED",
        }
    return {
        "readiness": "Ready",
        "semester_1_average": round(features["semester_1_avg"], 2),
        "semester_2_average": round(features["semester_2_avg"], 2),
        "semester_summary_status": "VALIDATED",
    }


def readiness(student_id):
    return student_semester_summary(student_id)["readiness"]


def student_dashboard_rows():
    rows = query("""SELECT s.user_id id,s.reg_no,s.level,s.repeats,s.reassessments,u.department,
        p.status AS prediction_status,p.model_version,p.model_outcome,p.official_decision,p.review_note AS decision_note
        FROM students s JOIN users u ON u.id=s.user_id
        LEFT JOIN predictions p ON p.id=(
            SELECT MAX(p2.id) FROM predictions p2 WHERE p2.student_id=s.user_id
        )
        ORDER BY s.reg_no""")
    for student in rows:
        student.update(student_semester_summary(student["id"]))
        if student["prediction_status"] is None:
            student["prediction_status"] = "NOT RUN"
            student["prediction_freshness"] = "NOT RUN"
    return rows


def prediction_staleness_reason(pred):
    try:
        active_version = get_model()["model_version"]
    except (KeyError, ValueError) as exc:
        return f"Active model metadata is unavailable: {exc}"
    saved_version = str(pred.get("model_version") or "")
    if saved_version != active_version:
        return f"Prediction used model {saved_version or 'unknown'}; active model is {active_version}."
    try:
        current_hash = student_features(pred["student_id"])[2]
    except ValueError:
        return "Student marks, registrations or attendance are incomplete or have changed."
    if current_hash != pred.get("input_hash"):
        return "Student marks, registrations or attendance changed after this prediction."
    return None


def sync_student_prediction_state(students, predictions):
    by_student = {row["student_id"]: row for row in predictions}
    for student in students:
        prediction = by_student.get(student["id"])
        if not prediction:
            continue
        student["prediction_status"] = prediction["status"]
        student["model_version"] = prediction.get("model_version")
        student["prediction_freshness"] = prediction.get("prediction_freshness")
        student["staleness_warning"] = prediction.get("staleness_warning")
        student["model_outcome"] = prediction.get("model_outcome")
        student["official_decision"] = prediction.get("official_decision")
        student["decision_note"] = prediction.get("review_note")


def snapshot_module_ids(input_snapshot):
    try:
        snapshot = json.loads(input_snapshot) if isinstance(input_snapshot, str) else input_snapshot
    except (TypeError, ValueError):
        return None
    if not isinstance(snapshot, dict) or not isinstance(snapshot.get("marks"), list):
        return None
    try:
        module_ids = {int(mark["module_id"]) for mark in snapshot["marks"]}
    except (KeyError, TypeError, ValueError):
        return None
    return module_ids or None


def prediction_module_rows(prediction):
    def unavailable(reason):
        app.logger.warning("Prediction %s module details unavailable: %s", prediction.get("id"), reason)
        return [{
            "module_code": "—",
            "module_title": "Module details unavailable",
            "cat": None,
            "sa": None,
            "final_mark": None,
            "attendance": reason,
        }]

    try:
        snapshot = json.loads(prediction["input_snapshot"]) if isinstance(prediction["input_snapshot"], str) else prediction["input_snapshot"]
        if not isinstance(snapshot, dict) or not isinstance(snapshot.get("marks"), list) or not snapshot["marks"]:
            return unavailable("This prediction has no saved module-mark snapshot.")
        marks = [{
            "module_id": int(mark["module_id"]),
            "cat": float(mark["cat"]),
            "sa": float(mark["sa"]),
            "status": str(mark["status"]),
        } for mark in snapshot["marks"]]
        attendance = snapshot.get("attendance_records", [])
        attendance_counts = {}
        for record in attendance:
            module_id = int(record["module_id"])
            counts = attendance_counts.setdefault(module_id, {"total": 0, "attended": 0})
            counts["total"] += 1
            if record["status"] in {"PRESENT", "LATE"}:
                counts["attended"] += 1
    except (KeyError, TypeError, ValueError, json.JSONDecodeError) as exc:
        return unavailable(f"Saved module data is invalid ({type(exc).__name__}).")

    module_ids = list(dict.fromkeys(mark["module_id"] for mark in marks))
    placeholders = ",".join(["%s"] * len(module_ids))
    modules = query(
        f"SELECT id,code,title FROM modules WHERE id IN ({placeholders})",
        tuple(module_ids),
    )
    module_by_id = {int(module["id"]): module for module in modules}
    rows = []
    for mark in marks:
        module = module_by_id.get(mark["module_id"])
        if not module:
            rows.append({
                "module_code": "—",
                "module_title": f"Module {mark['module_id']} is no longer available",
                "cat": mark["cat"],
                "sa": mark["sa"],
                "final_mark": round(mark["cat"] + mark["sa"], 2),
                "mark_status": mark["status"],
                "attendance": "Module record unavailable",
            })
            continue
        counts = attendance_counts.get(mark["module_id"], {"total": 0, "attended": 0})
        attendance_rate = round(100 * counts["attended"] / counts["total"], 2) if counts["total"] else None
        rows.append({
            "module_code": module["code"],
            "module_title": module["title"],
            "cat": mark["cat"],
            "sa": mark["sa"],
            "final_mark": round(mark["cat"] + mark["sa"], 2),
            "mark_status": mark["status"],
            "attendance": f"{counts['attended']}/{counts['total']} ({attendance_rate}%)" if attendance_rate is not None else "No attendance snapshot",
        })
    return rows


def repeat_module_rows(marks, module_ids):
    if module_ids is None:
        return [{
            "module_code": "—",
            "module_title": "Unable to identify modules from this saved prediction",
            "final_mark": None,
            "repeat_reason": "Contact the Registrar to verify repeat requirements against the official mark sheet.",
        }]

    repeats = [{
        "module_code": mark["module_code"],
        "module_title": mark["module_title"],
        "final_mark": mark["final_mark"],
        "repeat_reason": "Below the configured 50-point threshold; the Registrar must confirm the official repeat rule.",
    } for mark in marks if mark["source_module_id"] in module_ids
        and mark["final_mark"] is not None and float(mark["final_mark"]) < 50]
    if repeats:
        return repeats
    return [{
        "module_code": "—",
        "module_title": "No module is below the configured 50-point threshold",
        "final_mark": None,
        "repeat_reason": "Ask the Registrar to identify any repeat module required by the official regulations.",
    }]


@lru_cache(maxsize=1)
def get_model():
    if not MODEL_PATH.exists():
        raise ValueError(f"Saved model not found at {MODEL_PATH}. Run the ML notebook first.")
    try:
        bundle = joblib.load(MODEL_PATH)  # Only load the model artifact generated by your own trusted notebook.
    except Exception as exc:
        raise ValueError(f"Could not load model artifact: {type(exc).__name__}")
    if not isinstance(bundle, dict) or "model" not in bundle or "features" not in bundle:
        raise ValueError("Invalid model bundle: expected model and features")
    if not MODEL_METADATA_PATH.exists():
        raise ValueError(f"Model metadata not found at {MODEL_METADATA_PATH}. Export metadata with the model.")
    try:
        source_metadata = json.loads(MODEL_METADATA_PATH.read_text(encoding="utf-8"))
    except (OSError, json.JSONDecodeError) as exc:
        raise ValueError(f"Could not load model metadata: {type(exc).__name__}") from exc
    if not isinstance(source_metadata, dict):
        raise ValueError("Invalid model metadata: expected a JSON object")

    artifact_version = str(bundle.get("model_version") or bundle.get("version") or "").strip()
    metadata_version = str(source_metadata.get("model_version") or source_metadata.get("version") or "").strip()
    if artifact_version and metadata_version and artifact_version != metadata_version:
        raise ValueError("Model version in metadata does not match the saved model artifact")
    model_version = metadata_version or artifact_version
    if not model_version:
        raise ValueError("Model metadata does not define model_version")

    artifact_features = list(bundle.get("feature_schema") or bundle["features"])
    metadata_features = list(source_metadata.get("feature_schema") or source_metadata.get("features") or artifact_features)
    if artifact_features != FEATURES or metadata_features != artifact_features:
        raise ValueError("Model feature schema does not match deployment schema. Retrain/export the model.")
    algorithm = source_metadata.get("algorithm") or bundle.get("algorithm")
    artifact_algorithm = bundle.get("algorithm")
    if algorithm and artifact_algorithm and algorithm != artifact_algorithm:
        raise ValueError("Algorithm in metadata does not match the saved model artifact")
    evaluation_date = source_metadata.get("evaluation_date") or bundle.get("evaluation_date") or bundle.get("date")
    test_metrics = source_metadata.get("test_metrics") or source_metadata.get("metrics") or bundle.get("test_metrics") or bundle.get("metrics")
    artifact_evaluation_date = bundle.get("evaluation_date") or bundle.get("date")
    artifact_metrics = bundle.get("test_metrics") or bundle.get("metrics")
    if source_metadata.get("evaluation_date") and artifact_evaluation_date and str(source_metadata["evaluation_date"]) != str(artifact_evaluation_date):
        raise ValueError("Evaluation date in metadata does not match the saved model artifact")
    if source_metadata.get("test_metrics") and artifact_metrics and source_metadata["test_metrics"] != artifact_metrics:
        raise ValueError("Test metrics in metadata do not match the saved model artifact")
    if not algorithm or not evaluation_date or not isinstance(test_metrics, dict) or not test_metrics:
        raise ValueError("Model metadata must include algorithm, evaluation_date and test_metrics")

    metadata = {
        "model_version": model_version,
        "algorithm": str(algorithm),
        "evaluation_date": str(evaluation_date),
        "feature_schema": metadata_features,
        "test_metrics": test_metrics,
        "note": source_metadata.get("note", "Model output is advisory; probabilities may not be calibrated."),
    }
    bundle.update({
        "model_version": model_version,
        "version": model_version,
        "algorithm": metadata["algorithm"],
        "evaluation_date": metadata["evaluation_date"],
        "feature_schema": metadata_features,
        "test_metrics": test_metrics,
        "metadata": metadata,
    })
    return bundle


def stale_predictions(student_id):
    execute("UPDATE predictions SET status='STALE' WHERE student_id=%s AND status IN ('PENDING','CONFIRMED')", (student_id,))


@app.get("/health")
def health():
    return jsonify(status="ok", database=os.getenv("DB_NAME", "student_promotion_deployment"))


@app.get("/me")
def me():
    u = current_user()
    return jsonify(csrf=session["csrf"], user={"id":u["id"],"username":u["username"],"role":u["role"],"department":u["department"]} if u else None)


@app.post("/api/login")
@app.post("/login")
def login():
    payload = request.get_json(silent=True) or request.form
    username = str(payload.get("username", "")).strip()
    password = str(payload.get("password", ""))
    u = query("SELECT * FROM users WHERE username=%s AND active=1", (username,), one=True)
    if not u or not check_password_hash(u["password_hash"], password):
        return jsonify(ok=False, msg="Invalid username or password"), 401
    session.clear(); session.permanent = True; session["uid"] = u["id"]; session["csrf"] = secrets.token_urlsafe(24)
    audit(u["id"], "Signed in")
    return jsonify(ok=True, msg="Signed in", csrf=session["csrf"])


@app.post("/logout")
def logout():
    u = current_user()
    if u: audit(u["id"], "Signed out")
    session.clear()
    return jsonify(ok=True, msg="Signed out")


@app.get("/")
@require(*ROLES)
def dashboard(u):
    role = u["role"]; blocks = []
    if role == "student":
        student = query("SELECT * FROM students WHERE user_id=%s", (u["id"],), one=True)
        if not student: abort(403)
        available = query("""SELECT m.id,m.code,m.title,m.credits,m.level,m.year,m.semester
            FROM modules m WHERE m.department=%s AND m.level=%s AND m.active=1
            AND NOT EXISTS (SELECT 1 FROM enrollments e WHERE e.module_id=m.id AND e.student_id=%s)
            ORDER BY m.year,m.semester,m.code""", (u["department"],student["level"],u["id"]))
        for m in available: m["action"] = [form("/register", "Register", hidden={"module_id":m["id"]})]
        regs = query("""SELECT m.code,m.title,m.credits,m.semester,r.status AS mark_status,e.created_at
            FROM enrollments e JOIN modules m ON m.id=e.module_id
            LEFT JOIN results r ON r.enrollment_id=e.id
            WHERE e.student_id=%s ORDER BY m.year,m.semester,m.code""", (u["id"],))
        blocks += [("Available modules",available,None),("My registrations",regs,None)]
        published = query("""SELECT id,official_decision AS decision,published_at,review_note AS official_reason,input_snapshot
            FROM predictions
            WHERE student_id=%s AND (
                status='PUBLISHED'
                OR (official_decision IS NOT NULL AND registrar_confirmed_by IS NOT NULL
                    AND registrar_confirmed_at IS NOT NULL AND admin_approved_by IS NOT NULL
                    AND admin_approved_at IS NOT NULL AND published_at IS NOT NULL)
            )
            ORDER BY published_at DESC,id DESC LIMIT 1""", (u["id"],), one=True)
        if published:
            published_module_ids = snapshot_module_ids(published["input_snapshot"])
            marks = query("""SELECT m.code AS module_code,m.title AS module_title,m.year AS academic_year,
                    m.id AS source_module_id,m.semester,m.credits,r.cat,r.sa,(r.cat+r.sa) AS final_mark,
                    COUNT(ar.id) AS attendance_sessions,
                    SUM(CASE WHEN ar.status='PRESENT' THEN 1 ELSE 0 END) AS present_sessions,
                    SUM(CASE WHEN ar.status='LATE' THEN 1 ELSE 0 END) AS late_sessions,
                    SUM(CASE WHEN ar.status='ABSENT' THEN 1 ELSE 0 END) AS absent_sessions,
                    CASE WHEN COUNT(ar.id)=0 THEN NULL
                         ELSE ROUND(100.0*SUM(CASE WHEN ar.status IN ('PRESENT','LATE') THEN 1 ELSE 0 END)/COUNT(ar.id),2)
                    END AS attendance_rate,
                    r.status AS result_status
                FROM results r JOIN enrollments e ON e.id=r.enrollment_id JOIN modules m ON m.id=e.module_id
                LEFT JOIN attendance_sessions ss ON ss.module_id=m.id
                LEFT JOIN attendance_records ar ON ar.session_id=ss.id AND ar.enrollment_id=e.id
                WHERE e.student_id=%s AND r.status='FORWARDED'
                GROUP BY r.id,m.code,m.title,m.year,m.semester,m.credits,r.cat,r.sa,r.status
                ORDER BY m.year,m.semester,m.code""", (u["id"],))
            if published_module_ids:
                marks = [mark for mark in marks if int(mark["source_module_id"]) in published_module_ids]
            repeats = repeat_module_rows(marks, published_module_ids) if published["decision"] == "REPEAT" else []
            for mark in marks:
                mark["official_decision"] = published["decision"]
                mark.pop("source_module_id", None)
            decision = [{"official_decision":published["decision"],"published_at":published["published_at"],"official_reason":published["official_reason"]}]
            blocks += [(f"Published official decision: {published['decision']}",decision,None),("Published module results",marks,None)]
            if published["decision"] == "REPEAT":
                blocks.append(("Modules to repeat — verify with Registrar",repeats,None))
        else:
            readiness_status=readiness(u["id"])
            next_step=("Complete the required marks and attendance, then have the HoD forward every module's marks. The Registrar can run a prediction once all prerequisites pass."
                if readiness_status.startswith("Blocked:")
                else "Academic data is ready. The Registrar must run and confirm a recommendation, then the Administrator must publish the official decision.")
            pending=[{"status":"AWAITING PUBLICATION","registered_modules":len(regs),"academic_readiness":readiness_status,"next_step":next_step}]
            blocks += [("Results pending publication",pending,None)]
    elif role == "lecturer":
        rows = mark_rows("WHERE m.lecturer_id=%s AND m.active=1", (u["id"],))
        for r in rows:
            r["action"] = []
            if r["status"] in ("REGISTERED","DRAFT"):
                r["action"].append(form("/marks/save","Save marks + attendance",["cat","sa","session_date","attendance_status"],hidden={"result_id":r["id"]},values={"session_date":date.today().isoformat()},options={"attendance_status":[["PRESENT","Present"],["ABSENT","Absent"],["LATE","Late"]]}))
                if r["status"] == "DRAFT": r["action"].append(form("/marks/submit","Submit to HoD",hidden={"result_id":r["id"]}))
        blocks.append(("My assigned module rosters",rows,None))
    elif role == "hod":
        lecturers = [[str(x["id"]),x["username"]] for x in query("SELECT id,username FROM users WHERE role='lecturer' AND active=1 AND department=%s",(u["department"],))]
        blocks.append(("Create module",[],form("/modules/create","Create module",["code","title","credits","level","year","semester","core","lecturer_id"],options={"core":[["1","Core"],["0","Elective"]],"semester":[["1","Semester 1"],["2","Semester 2"]],"lecturer_id":lecturers})))
        mods = query("SELECT id,code,title,credits,level,year,semester,IF(core=1,'Core','Elective') module_type,lecturer_id FROM modules WHERE department=%s ORDER BY year DESC,code",(u["department"],))
        for m in mods:
            m["action"] = [form("/modules/edit","Edit module",["title","credits","year","semester","core","lecturer_id"],hidden={"module_id":m["id"]},values={"title":m["title"],"credits":m["credits"],"year":m["year"],"semester":m["semester"],"core":"1" if m["module_type"]=="Core" else "0","lecturer_id":str(m["lecturer_id"])},options={"core":[["1","Core"],["0","Elective"]],"semester":[["1","Semester 1"],["2","Semester 2"]],"lecturer_id":lecturers})]
        blocks.append(("Department modules",mods,None))
        rows=mark_rows("WHERE m.department=%s AND r.status IN ('SUBMITTED','FORWARDED')",(u["department"],))
        for r in rows:
            if r["status"]=="SUBMITTED": r["action"]=[form("/marks/review","Forward to both",hidden={"result_id":r["id"],"decision":"FORWARD"}),form("/marks/review","Return to lecturer",["reason"],hidden={"result_id":r["id"],"decision":"RETURN"})]
        blocks.append(("Department marks for verification — forward to Registrar + Administrator",rows,None))
    elif role == "registrar":
        students=student_dashboard_rows()
        for s in students:
            s["action"]=[form("/predictions/run","Run prediction",hidden={"student_id":s["id"]}),form("/students/history","Update academic history",["repeats","reassessments"],hidden={"student_id":s["id"]},values={"repeats":s["repeats"],"reassessments":s["reassessments"]})]
        predictions=prediction_rows("registrar")
        sync_student_prediction_state(students,predictions)
        blocks += [("Students",students,None),("HoD-forwarded marks",mark_rows("WHERE r.status='FORWARDED'"),None)]
        blocks.append(("Predictions for Registrar review",predictions,form("/predictions/run","Run batch predictions",hidden={"student_id":"ALL"})))
        blocks.append(("Create student",[],form("/students/create","Create student",["username","password","reg_no","level" ])))
    elif role == "admin":
        students=student_dashboard_rows()
        for s in students:
            s["action"]=[form("/predictions/run","Run prediction",hidden={"student_id":s["id"]})]
        predictions=prediction_rows("admin")
        sync_student_prediction_state(students,predictions)
        admin_students=[{**{key:s[key] for key in ("reg_no","level","repeats","reassessments","department")},"action":s["action"]} for s in students]
        blocks += [("Predictions and approval",predictions,None),("HoD-forwarded marks",mark_rows("WHERE r.status='FORWARDED'"),None),("Students",admin_students,form("/predictions/run","Run batch predictions",hidden={"student_id":"ALL"}))]
        blocks.append(("Create department",[],form("/departments/create","Add department",["name"])))
        depts=query("SELECT id,name FROM departments ORDER BY name")
        for d in depts:
            d["action"]=[form("/departments/delete","Remove",hidden={"department_id":d["id"]})]
        blocks.append(("Departments",depts,None))
        blocks.append(("Create staff user",[],form("/users/create","Create account",["username","password","role","department"],options={"role":[["admin","Administrator"],["registrar","Registrar"],["lecturer","Lecturer"],["hod","Head of Department"]],"department":[[name,name] for name in department_names()]})))
        users=query("SELECT id,username,role,department,active,created_at FROM users ORDER BY id")
        role_opts=[["admin","Administrator"],["registrar","Registrar"],["lecturer","Lecturer"],["hod","Head of Department"]]
        dep_opts=[[n,n] for n in department_names()]
        for x in users:
            fields=["username","role","department","password"] if x["role"]!="student" else ["username","department","password"]
            x["action"]=[form("/users/edit","Save changes",fields,hidden={"user_id":x["id"]},values={"username":x["username"],"role":x["role"],"department":x["department"]},options={"role":role_opts,"department":dep_opts})]
            if x["id"] != u["id"]: x["action"].append(form("/users/toggle","Activate / deactivate",hidden={"user_id":x["id"]}))
        blocks += [("User accounts",users,None),("Audit logs",query("SELECT a.id,COALESCE(u.username,'system') actor,a.action AS event,a.created_at FROM audit_logs a LEFT JOIN users u ON u.id=a.user_id ORDER BY a.id DESC LIMIT 300"),None)]
    response = {"blocks": blocks}
    if role in {"admin", "registrar"}:
        try:
            response["model_metadata"] = get_model()["metadata"]
        except ValueError as exc:
            app.logger.warning("Active model metadata is unavailable: %s", exc)
            response["model_metadata_error"] = f"Active model metadata is unavailable: {exc}"
    return jsonify(**response)


def normalize_class_scores(raw_scores):
    scores = json.loads(raw_scores) if isinstance(raw_scores, str) else raw_scores
    if not isinstance(scores, dict):
        raise ValueError("Class scores must be a JSON object")

    if set(scores) == {"legacy_scores"}:
        legacy = scores["legacy_scores"]
        if not isinstance(legacy, str):
            raise ValueError("Legacy class scores must be text")
        pattern = re.compile(r"\b(PROMOTED|REPEAT|REVIEW)\b\s*[:=]?\s*(-?\d+(?:\.\d+)?(?:[eE][+-]?\d+)?)", re.IGNORECASE)
        matches = list(pattern.finditer(legacy))
        residue = pattern.sub("", legacy)
        if not matches or re.sub(r"[,\s;|]", "", residue):
            raise ValueError("Legacy class score text has an unsupported format")
        items = [(match.group(1), match.group(2)) for match in matches]
    else:
        items = list(scores.items())

    normalized = {}
    for label, score in items:
        label = str(label).upper()
        if label not in {"PROMOTED", "REPEAT", "REVIEW"} or label in normalized:
            raise ValueError("Class scores contain an unknown or duplicate class")
        try:
            value = float(score)
        except (TypeError, ValueError):
            raise ValueError(f"Class score for {label} is not numeric") from None
        if not np.isfinite(value) or not 0 <= value <= 1:
            raise ValueError(f"Class score for {label} is outside 0–1")
        normalized[label] = value

    if set(normalized) != {"PROMOTED", "REPEAT", "REVIEW"}:
        raise ValueError("Class scores do not contain all expected outcomes")
    return [
        {"label": label, "score": value}
        for label, value in sorted(normalized.items(), key=lambda item: -item[1])
    ]


def prediction_rows(viewer):
    rows=query("""SELECT p.id,s.user_id AS student_id,s.reg_no,p.model_version,p.model_outcome,p.class_scores,p.status,p.official_decision,p.review_note,
        CONCAT(c.username,' · ',DATE_FORMAT(p.registrar_confirmed_at,'%%Y-%%m-%%d %%H:%%i')) AS registrar_confirmation,
        CONCAT(a.username,' · ',DATE_FORMAT(p.admin_approved_at,'%%Y-%%m-%%d %%H:%%i')) AS admin_approval
        FROM students s
        LEFT JOIN predictions p ON p.id=(
            SELECT MAX(p2.id) FROM predictions p2 WHERE p2.student_id=s.user_id
        )
        LEFT JOIN users c ON c.id=p.registrar_confirmed_by LEFT JOIN users a ON a.id=p.admin_approved_by
        ORDER BY s.reg_no""")
    for p in rows:
        if p["id"] is None:
            p["status"] = "NOT RUN"
            p["class_scores"] = []
            p["class_scores_error"] = None
            p["prediction_freshness"] = "NOT RUN"
            p["readiness"] = readiness(p["student_id"])
            p["action"] = [form("/predictions/run","Run prediction",hidden={"student_id":p["student_id"]})]
            continue
        try:
            p["class_scores"] = normalize_class_scores(p["class_scores"])
            p["class_scores_error"] = None
        except ValueError as exc:
            app.logger.warning("Prediction %s class scores unavailable: %s", p["id"], exc)
            p["class_scores"] = []
            p["class_scores_error"] = "Scores unavailable: saved prediction has an unsupported score format."
        full = query("SELECT * FROM predictions WHERE id=%s",(p["id"],),one=True)
        stale_reason = prediction_staleness_reason(full)
        p["prediction_freshness"] = "STALE" if stale_reason or p["status"] == "STALE" else "CURRENT"
        p["module_marks"] = prediction_module_rows(full)
        if stale_reason:
            p["staleness_warning"] = stale_reason
        elif p["status"] == "STALE":
            p["staleness_warning"] = "This prediction was invalidated and must be rerun before review."
        else:
            p["staleness_warning"] = None
        if stale_reason and p["status"] in ("PENDING","CONFIRMED"):
            execute("UPDATE predictions SET status='STALE' WHERE id=%s",(p["id"],))
            p["status"] = "STALE"
            p["prediction_freshness"] = "STALE"
        if viewer=="registrar" and p["status"]=="PENDING":
            p["action"]=[form("/predictions/review","Confirm recommendation",["review_note"],hidden={"prediction_id":p["id"],"decision":"CONFIRM"}),form("/predictions/review","Return recommendation",["review_note"],hidden={"prediction_id":p["id"],"decision":"RETURN"})]
        elif viewer=="admin" and p["status"]=="CONFIRMED":
            decision_options=[["PROMOTED","PROMOTED"],["REPEAT","REPEAT"],["REVIEW","REVIEW"]]
            defaults={"official_decision":p["model_outcome"]} if p.get("model_outcome") in {"PROMOTED","REPEAT","REVIEW"} else {}
            p["action"]=[form("/predictions/approve","Approve and publish",["official_decision","review_note"],hidden={"prediction_id":p["id"]},options={"official_decision":decision_options},defaults=defaults),form("/predictions/return","Return to Registrar",["review_note"],hidden={"prediction_id":p["id"]})]
        elif p["status"] in ("NOT RUN","STALE","RETURNED"):
            p["action"]=[form("/predictions/run","Run prediction",hidden={"student_id":p["student_id"]})]
        else: p["action"]=[]
    return rows


@action("/register","student")
def register(u,f):
    module_id=as_int(f,"module_id",1)
    def work(cur):
        cur.execute("SELECT id FROM modules WHERE id=%s AND department=%s AND level=(SELECT level FROM students WHERE user_id=%s) AND active=1 FOR UPDATE",(module_id,u["department"],u["id"]))
        if not cur.fetchone(): raise ValueError("This module is not eligible for your programme and level")
        cur.execute("SELECT id FROM enrollments WHERE student_id=%s AND module_id=%s",(u["id"],module_id))
        if cur.fetchone(): raise ValueError("You are already registered for this module")
        cur.execute("INSERT INTO enrollments(student_id,module_id) VALUES(%s,%s)",(u["id"],module_id))
        cur.execute("INSERT INTO results(enrollment_id) SELECT id FROM enrollments WHERE student_id=%s AND module_id=%s",(u["id"],module_id))
        cur.execute("UPDATE predictions SET status='STALE' WHERE student_id=%s AND status IN ('PENDING','CONFIRMED')",(u["id"],))
    transaction(work); return "Module registration completed"


@action("/marks/save","lecturer")
def save_marks(u,f):
    rid=as_int(f,"result_id",1); cat=float(required(f,"cat")); sa=float(required(f,"sa"))
    if not (0<=cat<=40 and 0<=sa<=60): raise ValueError("CAT must be 0–40 and SA must be 0–60")
    day=required(f,"session_date")
    try: date.fromisoformat(day)
    except ValueError: raise ValueError("Attendance date must be a valid date")
    attendance_status=required(f,"attendance_status").upper()
    if attendance_status not in {"PRESENT","ABSENT","LATE"}: raise ValueError("Attendance status must be Present, Absent or Late")
    def work(cur):
        cur.execute("SELECT r.id,e.id enrollment_id,e.student_id,e.module_id FROM results r JOIN enrollments e ON e.id=r.enrollment_id JOIN modules m ON m.id=e.module_id WHERE r.id=%s AND m.lecturer_id=%s AND r.status IN ('REGISTERED','DRAFT') FOR UPDATE",(rid,u["id"]))
        row=cur.fetchone()
        if not row: raise ValueError("You can edit only draft/unsubmitted marks for your assigned module roster")
        cur.execute("UPDATE results SET cat=%s,sa=%s,status='DRAFT',updated_at=NOW() WHERE id=%s",(cat,sa,rid))
        cur.execute("INSERT INTO attendance_sessions(module_id,session_date,created_by) VALUES(%s,%s,%s) ON DUPLICATE KEY UPDATE id=LAST_INSERT_ID(id)",(row["module_id"],day,u["id"]))
        session_id=cur.lastrowid
        cur.execute("INSERT INTO attendance_records(session_id,enrollment_id,status,marked_by) VALUES(%s,%s,%s,%s) ON DUPLICATE KEY UPDATE status=VALUES(status),marked_by=VALUES(marked_by),marked_at=NOW()",(session_id,row["enrollment_id"],attendance_status,u["id"]))
        cur.execute("UPDATE predictions SET status='STALE' WHERE student_id=%s AND status IN ('PENDING','CONFIRMED')",(row["student_id"],))
    transaction(work); return "Draft marks and attendance saved together"


@action("/marks/submit","lecturer")
def submit_marks(u,f):
    rid=as_int(f,"result_id",1)
    def work(cur):
        cur.execute("""SELECT r.id,e.id enrollment_id,e.student_id,r.cat,r.sa,
            EXISTS(SELECT 1 FROM attendance_records ar WHERE ar.enrollment_id=e.id) attendance_recorded
            FROM results r JOIN enrollments e ON e.id=r.enrollment_id JOIN modules m ON m.id=e.module_id
            WHERE r.id=%s AND m.lecturer_id=%s AND r.status='DRAFT' FOR UPDATE""",(rid,u["id"]))
        r=cur.fetchone()
        if not r or r["cat"] is None or r["sa"] is None: raise ValueError("Save valid draft marks before submitting")
        if not r["attendance_recorded"]: raise ValueError("Record this student's attendance with the draft marks before submitting to HoD")
        if not (0<=float(r["cat"])<=40 and 0<=float(r["sa"])<=60): raise ValueError("Draft CAT/SA marks are outside the allowed ranges")
        cur.execute("UPDATE results SET status='SUBMITTED',submitted_at=NOW(),updated_at=NOW() WHERE id=%s",(rid,))
        cur.execute("UPDATE predictions SET status='STALE' WHERE student_id=%s AND status IN ('PENDING','CONFIRMED')",(r["student_id"],))
    transaction(work); return "Marks submitted to HoD; editing is locked until returned"


@action("/attendance/save","lecturer")
def save_attendance(u,f):
    day=required(f,"session_date")
    try: date.fromisoformat(day)
    except ValueError: raise ValueError("Session date must be a valid date")
    entries=[]
    for key,value in f.items():
        if not key.startswith("stu_"): continue
        try: rid=int(key[4:])
        except ValueError: continue
        status=str(value).upper()
        if status not in {"PRESENT","ABSENT","LATE"}: raise ValueError("Attendance must be Present, Absent or Late")
        entries.append((rid,status))
    if not entries: raise ValueError("No students were included in the attendance sheet")
    def work(cur):
        sessions={}
        for rid,status in entries:
            cur.execute("SELECT r.id,e.id enrollment_id,e.student_id,e.module_id FROM results r JOIN enrollments e ON e.id=r.enrollment_id JOIN modules m ON m.id=e.module_id WHERE r.id=%s AND m.lecturer_id=%s",(rid,u["id"]))
            row=cur.fetchone()
            if not row: raise ValueError("Attendance can be recorded only for students registered in your assigned modules")
            mid=row["module_id"]
            if mid not in sessions:
                cur.execute("INSERT INTO attendance_sessions(module_id,session_date,created_by) VALUES(%s,%s,%s) ON DUPLICATE KEY UPDATE id=LAST_INSERT_ID(id)",(mid,day,u["id"]))
                sessions[mid]=cur.lastrowid
            cur.execute("INSERT INTO attendance_records(session_id,enrollment_id,status,marked_by) VALUES(%s,%s,%s,%s) ON DUPLICATE KEY UPDATE status=VALUES(status),marked_by=VALUES(marked_by),marked_at=NOW()",(sessions[mid],row["enrollment_id"],status,u["id"]))
            cur.execute("UPDATE predictions SET status='STALE' WHERE student_id=%s AND status IN ('PENDING','CONFIRMED')",(row["student_id"],))
    transaction(work); return f"Attendance saved for {len(entries)} student(s) on {day}"


@action("/modules/create","hod")
def create_module(u,f):
    code=required(f,"code").upper(); title=required(f,"title"); credits=as_int(f,"credits",1,60); level=as_int(f,"level",1,10); year=required(f,"year"); sem=as_int(f,"semester",1,2); core=as_int(f,"core",0,1); lecturer=as_int(f,"lecturer_id",1)
    one=query("SELECT id FROM users WHERE id=%s AND role='lecturer' AND active=1 AND department=%s",(lecturer,u["department"]),one=True)
    if not one: raise ValueError("Choose an active lecturer in your department")
    execute("INSERT INTO modules(code,title,credits,level,year,semester,core,department,lecturer_id) VALUES(%s,%s,%s,%s,%s,%s,%s,%s,%s)",(code,title,credits,level,year,sem,core,u["department"],lecturer))
    if core:
        execute("UPDATE predictions p JOIN students s ON s.user_id=p.student_id JOIN users su ON su.id=s.user_id SET p.status='STALE' WHERE su.department=%s AND s.level=%s AND p.status IN ('PENDING','CONFIRMED')",(u["department"],level))
    return "Module created and lecturer assigned"


@action("/modules/edit","hod")
def edit_module(u,f):
    mid=as_int(f,"module_id",1); title=required(f,"title"); credits=as_int(f,"credits",1,60); year=required(f,"year"); sem=as_int(f,"semester",1,2); core=as_int(f,"core",0,1); lecturer=as_int(f,"lecturer_id",1)
    mod=query("SELECT * FROM modules WHERE id=%s AND department=%s",(mid,u["department"]),one=True)
    if not mod: raise ValueError("Module not found in your department")
    if not query("SELECT id FROM users WHERE id=%s AND role='lecturer' AND active=1 AND department=%s",(lecturer,u["department"]),one=True): raise ValueError("Invalid lecturer")
    if query("SELECT r.id FROM results r JOIN enrollments e ON e.id=r.enrollment_id WHERE e.module_id=%s AND r.status IN ('SUBMITTED','FORWARDED') LIMIT 1",(mid,),one=True) and lecturer != mod["lecturer_id"]: raise ValueError("Cannot reassign a lecturer while marks are submitted/forwarded")
    if query("SELECT r.id FROM results r JOIN enrollments e ON e.id=r.enrollment_id WHERE e.module_id=%s AND r.status='FORWARDED' LIMIT 1",(mid,),one=True) and (credits!=int(mod["credits"]) or year!=mod["year"] or sem!=int(mod["semester"]) or core!=int(mod["core"])):
        raise ValueError("Credits, year, semester and type are locked after marks were forwarded. Return the marks first.")
    execute("UPDATE modules SET title=%s,credits=%s,year=%s,semester=%s,core=%s,lecturer_id=%s WHERE id=%s",(title,credits,year,sem,core,lecturer,mid))
    execute("UPDATE predictions p JOIN enrollments e ON e.student_id=p.student_id SET p.status='STALE' WHERE e.module_id=%s AND p.status IN ('PENDING','CONFIRMED')",(mid,))
    return "Module updated; affected predictions invalidated"


@action("/marks/review","hod")
def review_marks(u,f):
    rid=as_int(f,"result_id",1); decision=required(f,"decision").upper()
    r=query("SELECT r.*,e.student_id,m.department FROM results r JOIN enrollments e ON e.id=r.enrollment_id JOIN modules m ON m.id=e.module_id WHERE r.id=%s AND m.department=%s",(rid,u["department"]),one=True)
    if not r: raise ValueError("Mark record is outside your department")
    if r["status"]!="SUBMITTED": raise ValueError("Only submitted marks can be reviewed")
    if decision=="FORWARD":
        execute("UPDATE results SET status='FORWARDED',forwarded_by=%s,forwarded_at=NOW(),return_reason=NULL,updated_at=NOW() WHERE id=%s",(u["id"],rid))
        stale_predictions(r["student_id"])
        return "Verified marks forwarded to both Registrar and Administrator"
    if decision=="RETURN":
        reason=required(f,"reason")
        execute("UPDATE results SET status='DRAFT',return_reason=%s,updated_at=NOW() WHERE id=%s",(reason,rid))
        stale_predictions(r["student_id"])
        return "Marks returned to lecturer for correction"
    raise ValueError("Unknown review action")


@action("/students/create","registrar")
def create_student(u,f):
    username=required(f,"username").lower(); password=password_hash(required(f,"password")); reg_no=required(f,"reg_no").upper(); level=as_int(f,"level",1,10)
    department=validate_department(u["department"])
    def work(cur):
        cur.execute("INSERT INTO users(username,password_hash,role,department) VALUES(%s,%s,'student',%s)",(username,password,department))
        uid=cur.lastrowid
        cur.execute("INSERT INTO students(user_id,reg_no,level) VALUES(%s,%s,%s)",(uid,reg_no,level))
    transaction(work); return "Student account and academic record created"


@action("/students/history","registrar")
def update_student_history(u,f):
    sid=as_int(f,"student_id",1); repeats=as_int(f,"repeats",0,20); reassessments=as_int(f,"reassessments",0,50)
    if not query("SELECT user_id FROM students WHERE user_id=%s",(sid,),one=True): raise ValueError("Student not found")
    execute("UPDATE students SET repeats=%s,reassessments=%s WHERE user_id=%s",(repeats,reassessments,sid))
    stale_predictions(sid)
    return "Validated academic history updated; existing unapproved predictions invalidated"


@action("/users/create","admin")
def create_user(u,f):
    username=required(f,"username").lower(); password=password_hash(required(f,"password")); role=required(f,"role").lower(); department=required(f,"department")
    if role not in {"admin","registrar","lecturer","hod"}: raise ValueError("Choose a staff role. Student accounts are created by Registrar.")
    department=validate_department(department)
    if query("SELECT id FROM users WHERE username=%s",(username,),one=True): raise ValueError("That username is already taken. Choose another.")
    execute("INSERT INTO users(username,password_hash,role,department) VALUES(%s,%s,%s,%s)",(username,password,role,department))
    return "User created with assigned role"


@action("/users/edit","admin")
def edit_user(u,f):
    uid=as_int(f,"user_id",1); t=query("SELECT * FROM users WHERE id=%s",(uid,),one=True)
    if not t: raise ValueError("User not found")
    username=required(f,"username").lower(); department=required(f,"department"); role=(f.get("role") or t["role"]).lower(); pw=(f.get("password") or "").strip()
    department=validate_department(department)
    if role not in ROLES or (role=="student")!=(t["role"]=="student"): raise ValueError("Invalid role change")
    if uid==u["id"] and role!=t["role"]: raise ValueError("You cannot change your own role")
    if t["role"]=="lecturer" and (role!="lecturer" or department!=t["department"]) and query("SELECT id FROM modules WHERE lecturer_id=%s LIMIT 1",(uid,),one=True):
        raise ValueError("This lecturer still teaches modules; reassign them first")
    if query("SELECT id FROM users WHERE username=%s AND id<>%s",(username,uid),one=True): raise ValueError("That username is already taken")
    if pw: execute("UPDATE users SET username=%s,role=%s,department=%s,password_hash=%s WHERE id=%s",(username,role,department,password_hash(pw),uid))
    else: execute("UPDATE users SET username=%s,role=%s,department=%s WHERE id=%s",(username,role,department,uid))
    if t["role"]=="student": stale_predictions(uid)
    return "User updated"


@action("/users/toggle","admin")
def toggle_user(u,f):
    uid=as_int(f,"user_id",1)
    if uid==u["id"]: raise ValueError("You cannot deactivate your own account")
    target=query("SELECT id,active FROM users WHERE id=%s",(uid,),one=True)
    if not target: raise ValueError("User not found")
    execute("UPDATE users SET active=%s WHERE id=%s",(0 if target["active"] else 1,uid))
    return "User account status updated"


@action("/departments/create","admin")
def create_department(u,f):
    name=required(f,"name").strip()
    if query("SELECT id FROM departments WHERE name=%s",(name,),one=True):
        raise ValueError("That department already exists")
    execute("INSERT INTO departments(name) VALUES(%s)",(name,))
    return "Department added"


@action("/departments/delete","admin")
def delete_department(u,f):
    did=as_int(f,"department_id",1)
    dep=query("SELECT name FROM departments WHERE id=%s",(did,),one=True)
    if not dep: raise ValueError("Department not found")
    if query("SELECT id FROM users WHERE department=%s LIMIT 1",(dep["name"],),one=True):
        raise ValueError("This department still has users assigned; reassign them first")
    execute("DELETE FROM departments WHERE id=%s",(did,))
    return "Department removed"


@action("/predictions/run","registrar","admin")
def run_predictions(u,f):
    target=required(f,"student_id")
    ids=[x["user_id"] for x in query("SELECT user_id FROM students ORDER BY user_id")] if target.upper()=="ALL" else [int(target)]
    bundle=get_model(); model=bundle["model"]; results=[]
    for sid in ids:
        try:
            features,snapshot,input_hash=student_features(sid)
            X=pd.DataFrame([[float(features[k]) for k in FEATURES]],columns=FEATURES)
            pred=str(model.predict(X)[0])
            probs=model.predict_proba(X)[0] if hasattr(model,"predict_proba") else []
            scores={str(c):round(float(p),6) for c,p in zip(getattr(model,"classes_",[]),probs)}
            stale_predictions(sid)
            execute("INSERT INTO predictions(student_id,model_outcome,class_scores,input_snapshot,input_hash,model_version,status,run_by) VALUES(%s,%s,%s,%s,%s,%s,'PENDING',%s)",(sid,pred,json.dumps(scores),json.dumps(snapshot,default=str),input_hash,bundle["model_version"],u["id"]))
            results.append({"student_id":sid,"status":"SCORED","outcome":pred,"scores":scores})
        except (ValueError,KeyError) as exc:
            results.append({"student_id":sid,"status":"NOT_SCORED","reason":str(exc)})
    regs={x["user_id"]:x["reg_no"] for x in query("SELECT user_id,reg_no FROM students")}
    done=[r for r in results if r["status"]=="SCORED"]; bad=[r for r in results if r["status"]!="SCORED"]
    audit(u["id"],f"Prediction batch: {len(done)} scored; {len(bad)} not scored")
    text=f"Prediction run complete: {len(done)} scored. Results and class scores are shown in the dashboard and await Registrar review."
    if bad:
        text += " " + f"{len(bad)} could not be scored: " + "; ".join(f"{regs.get(r['student_id'],r['student_id'])} - {r['reason']}" for r in bad)
    if not done: return {"ok":False,"msg":"NOT_SCORED - " + text}
    return text


@action("/predictions/review","registrar")
def registrar_review(u,f):
    pid=as_int(f,"prediction_id",1); decision=required(f,"decision").upper(); note=required(f,"review_note")
    p=query("SELECT * FROM predictions WHERE id=%s",(pid,),one=True)
    if not p or p["status"]!="PENDING": raise ValueError("Only pending predictions can be reviewed")
    stale_reason=prediction_staleness_reason(p)
    if stale_reason:
        execute("UPDATE predictions SET status='STALE' WHERE id=%s",(pid,))
        raise ValueError(f"Prediction is stale: {stale_reason} Rerun the prediction before review.")
    if decision=="CONFIRM":
        execute("UPDATE predictions SET status='CONFIRMED',registrar_confirmed_by=%s,registrar_confirmed_at=NOW(),review_note=%s WHERE id=%s",(u["id"],note,pid)); return "Prediction confirmed by Registrar; awaiting Administrator approval"
    if decision=="RETURN":
        execute("UPDATE predictions SET status='RETURNED',review_note=%s WHERE id=%s",(note,pid)); return "Prediction returned with verification note"
    raise ValueError("Invalid Registrar decision")


@action("/predictions/approve","admin")
def admin_approve(u,f):
    pid=as_int(f,"prediction_id",1)
    p=query("SELECT * FROM predictions WHERE id=%s",(pid,),one=True)
    if not p or p["status"]!="CONFIRMED" or not p["registrar_confirmed_by"]:
        raise ValueError("Administrator cannot approve: Registrar confirmation is required first")
    decision=str(f.get("official_decision") or p.get("model_outcome") or "").upper()
    if decision not in {"PROMOTED","REPEAT","REVIEW"}:
        raise ValueError("Official decision must be PROMOTED, REPEAT or REVIEW")
    note=required(f,"review_note")
    stale_reason=prediction_staleness_reason(p)
    if stale_reason:
        execute("UPDATE predictions SET status='STALE' WHERE id=%s",(pid,))
        raise ValueError(f"Prediction is stale: {stale_reason} Rerun and review it.")
    execute("UPDATE predictions SET status='PUBLISHED',official_decision=%s,review_note=%s,admin_approved_by=%s,admin_approved_at=NOW(),published_at=NOW() WHERE id=%s",(decision,note,u["id"],pid))
    return f"Official decision {decision} approved and published to the student"


@action("/predictions/return","admin")
def admin_return(u,f):
    pid=as_int(f,"prediction_id",1); note=required(f,"review_note")
    p=query("SELECT * FROM predictions WHERE id=%s",(pid,),one=True)
    if not p or p["status"]!="CONFIRMED": raise ValueError("Only Registrar-confirmed predictions can be returned by Administrator")
    stale_reason=prediction_staleness_reason(p)
    if stale_reason:
        execute("UPDATE predictions SET status='STALE' WHERE id=%s",(pid,))
        raise ValueError(f"Prediction is stale: {stale_reason} Rerun it before returning it.")
    execute("UPDATE predictions SET status='PENDING',registrar_confirmed_by=NULL,registrar_confirmed_at=NULL,review_note=%s WHERE id=%s",(note,pid))
    return "Returned to Registrar for a new verification; it is not published"


try:
    app.logger.info("Model check OK: %s version %s", MODEL_PATH.name, get_model().get("version"))
except ValueError as exc:
    app.logger.warning("Model check failed at startup: %s", exc)


if __name__ == "__main__":
    app.run(host=os.getenv("HOST","127.0.0.1"),port=int(os.getenv("PORT","5000")),debug=os.getenv("FLASK_DEBUG","0")=="1")
