import unittest
from unittest.mock import patch

from werkzeug.security import check_password_hash

import backend.app as api


PASSWORD = "StrongPassword9"
DEPARTMENT = "Information Technology"


class AccountWorkflowTests(unittest.TestCase):
    def test_admin_can_create_staff_account_that_can_sign_in(self):
        admin = {
            "id": 10,
            "username": "system-admin",
            "role": "admin",
            "department": DEPARTMENT,
            "active": 1,
        }
        statements = []

        def query(sql, args=(), one=False):
            if "SELECT id,username,role,department,active FROM users" in sql:
                return admin
            if sql == "SELECT name FROM departments ORDER BY name":
                return [{"name": DEPARTMENT}]
            if "SELECT id FROM users WHERE username=%s" in sql:
                return None
            raise AssertionError(f"Unexpected query: {sql}")

        client = api.app.test_client()
        with patch.object(api, "query", side_effect=query), patch.object(
            api, "execute", side_effect=lambda sql, args=(): statements.append((sql, args))
        ), patch.object(api, "audit"):
            for role in ("admin", "registrar", "hod", "lecturer"):
                username = f"new-{role}"
                with client.session_transaction() as state:
                    state["uid"] = admin["id"]
                    state["csrf"] = "test-csrf"
                response = client.post("/users/create", data={
                    "csrf": "test-csrf",
                    "username": username,
                    "password": PASSWORD,
                    "role": role,
                    "department": DEPARTMENT,
                })
                self.assertEqual(response.status_code, 200, role)
                self.assertTrue(response.get_json()["ok"], role)
                insert = next(args for sql, args in statements if sql.startswith("INSERT INTO users") and args[0] == username)
                self.assertEqual((insert[0], insert[2], insert[3]), (username, role, DEPARTMENT))
                self.assertTrue(check_password_hash(insert[1], PASSWORD))

                account = {
                    "id": 25,
                    "username": insert[0],
                    "role": insert[2],
                    "department": insert[3],
                    "active": 1,
                    "password_hash": insert[1],
                }
                with patch.object(api, "query", return_value=account):
                    response = client.post("/login", data={"username": username, "password": PASSWORD})
                self.assertEqual(response.status_code, 200, role)
                self.assertTrue(response.get_json()["ok"], role)

    def test_registrar_can_create_student_account_that_can_sign_in(self):
        registrar = {
            "id": 11,
            "username": "registrar",
            "role": "registrar",
            "department": DEPARTMENT,
            "active": 1,
        }

        class Cursor:
            lastrowid = 0

            def __init__(self):
                self.statements = []

            def execute(self, sql, args=()):
                self.statements.append((sql, args))
                if sql.startswith("INSERT INTO users"):
                    self.lastrowid = 30

        cursors = []

        def query(sql, args=(), one=False):
            if "SELECT id,username,role,department,active FROM users" in sql:
                return registrar
            if sql == "SELECT name FROM departments ORDER BY name":
                return [{"name": DEPARTMENT}]
            raise AssertionError(f"Unexpected query: {sql}")

        def transaction(work):
            cursor = Cursor()
            work(cursor)
            cursors.append(cursor)

        client = api.app.test_client()
        with client.session_transaction() as state:
            state["uid"] = registrar["id"]
            state["csrf"] = "test-csrf"
        with patch.object(api, "query", side_effect=query), patch.object(
            api, "transaction", side_effect=transaction
        ), patch.object(api, "audit"):
            response = client.post("/students/create", data={
                "csrf": "test-csrf",
                "username": "new-student",
                "password": PASSWORD,
                "reg_no": "STU-0001",
                "level": "1",
            })

        self.assertEqual(response.status_code, 200)
        self.assertTrue(response.get_json()["ok"])
        statements = cursors[0].statements
        user_insert = next(args for sql, args in statements if sql.startswith("INSERT INTO users"))
        student_insert = next(args for sql, args in statements if sql.startswith("INSERT INTO students"))
        self.assertEqual((user_insert[0], user_insert[2]), ("new-student", DEPARTMENT))
        self.assertTrue(check_password_hash(user_insert[1], PASSWORD))
        self.assertEqual(student_insert, (30, "STU-0001", 1))

        account = {
            "id": 30,
            "username": user_insert[0],
            "role": "student",
            "department": user_insert[2],
            "active": 1,
            "password_hash": user_insert[1],
        }
        with patch.object(api, "query", return_value=account), patch.object(api, "audit"):
            response = client.post("/login", data={"username": "new-student", "password": PASSWORD})
        self.assertEqual(response.status_code, 200)
        self.assertTrue(response.get_json()["ok"])

    def test_staff_account_cannot_use_unknown_department(self):
        admin = {
            "id": 10,
            "username": "system-admin",
            "role": "admin",
            "department": DEPARTMENT,
            "active": 1,
        }

        def query(sql, args=(), one=False):
            if "SELECT id,username,role,department,active FROM users" in sql:
                return admin
            if sql == "SELECT name FROM departments ORDER BY name":
                return []
            if "SELECT id FROM users WHERE username=%s" in sql:
                return None
            raise AssertionError(f"Unexpected query: {sql}")

        client = api.app.test_client()
        with client.session_transaction() as state:
            state["uid"] = admin["id"]
            state["csrf"] = "test-csrf"
        with patch.object(api, "query", side_effect=query), patch.object(
            api, "execute"
        ) as execute, patch.object(api, "audit"):
            response = client.post("/users/create", data={
                "csrf": "test-csrf",
                "username": "not-assigned",
                "password": PASSWORD,
                "role": "lecturer",
                "department": "Unknown department",
            })

        self.assertEqual(response.status_code, 400)
        self.assertIn("existing department", response.get_json()["msg"])
        execute.assert_not_called()


if __name__ == "__main__":
    unittest.main()
