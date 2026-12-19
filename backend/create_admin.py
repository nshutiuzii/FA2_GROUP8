"""Create the first system administrator interactively after deploy.sql is imported."""
import os, getpass
from dotenv import load_dotenv
import pymysql
from werkzeug.security import generate_password_hash
from pathlib import Path
load_dotenv(Path(__file__).resolve().parent / '.env')
name=input('Admin username: ').strip().lower()
department=input('Department (e.g. Information Technology): ').strip()
pw=getpass.getpass('Strong password (10+ chars, upper/lower/number): ')
if not name or len(name)>60:
    raise SystemExit('Username must contain 1–60 characters.')
if not department or len(department)>60:
    raise SystemExit('Department must contain 1–60 characters.')
if len(pw)<10 or not any(c.isupper() for c in pw) or not any(c.islower() for c in pw) or not any(c.isdigit() for c in pw):
    raise SystemExit('Password does not meet the policy.')
conn=pymysql.connect(host=os.getenv('DB_HOST','127.0.0.1'),port=int(os.getenv('DB_PORT','3306')),user=os.getenv('DB_USER','root'),password=os.getenv('DB_PASSWORD',''),database=os.getenv('DB_NAME','student_promotion_deployment'),charset='utf8mb4')
try:
    with conn.cursor() as cur:
        cur.execute("SELECT id FROM users WHERE username=%s",(name,))
        if cur.fetchone():
            raise SystemExit('That username already exists.')
        cur.execute("INSERT IGNORE INTO departments(name) VALUES(%s)",(department,))
        cur.execute("INSERT INTO users(username,password_hash,role,department) VALUES(%s,%s,'admin',%s)",(name,generate_password_hash(pw,method='scrypt'),department))
    conn.commit()
    print('Administrator account and initial department created.')
except Exception:
    conn.rollback()
    raise
finally: conn.close()
