"""Create synthetic demo accounts (one per role) after deploy.sql is imported. Safe to run twice."""
import os
from pathlib import Path
import pymysql
from dotenv import load_dotenv
from werkzeug.security import generate_password_hash
load_dotenv(Path(__file__).resolve().parent / ".env")
DEPT = "Information Technology"
USERS = [("admin", "Admin@2026", "admin"), ("registrar", "Registrar@2026", "registrar"), ("lecturer", "Lecturer@2026", "lecturer"),
         ("hod", "Hod@Dept2026", "hod"), ("student", "Student@2026", "student")]
conn = pymysql.connect(host=os.getenv("DB_HOST", "127.0.0.1"), port=int(os.getenv("DB_PORT", "3306")), user=os.getenv("DB_USER", "root"),
                       password=os.getenv("DB_PASSWORD", ""), database=os.getenv("DB_NAME", "student_promotion_deployment"), charset="utf8mb4")
with conn, conn.cursor() as cur:
    cur.execute("INSERT IGNORE INTO departments(name) VALUES(%s)", (DEPT,))
    ids = {}
    for name, pw, role in USERS:
        cur.execute("SELECT id FROM users WHERE username=%s", (name,))
        row = cur.fetchone()
        if not row:
            cur.execute("INSERT INTO users(username,password_hash,role,department) VALUES(%s,%s,%s,%s)", (name, generate_password_hash(pw, method="scrypt"), role, DEPT))
            row = (cur.lastrowid,)
        ids[name] = row[0]
    cur.execute("INSERT IGNORE INTO students(user_id,reg_no,level) VALUES(%s,'26RP99999',7)", (ids["student"],))
    for code, title, sem in [("ITLML801", "Machine Learning", 1), ("ITLDB701", "Database Management", 2)]:
        cur.execute("INSERT IGNORE INTO modules(code,title,credits,level,year,semester,core,department,lecturer_id) VALUES(%s,%s,12,7,'2026/2027',%s,1,%s,%s)", (code, title, sem, DEPT, ids["lecturer"]))
    conn.commit()
print("Demo accounts ready:", ", ".join(f"{u}/{p}" for u, p, _ in USERS))
