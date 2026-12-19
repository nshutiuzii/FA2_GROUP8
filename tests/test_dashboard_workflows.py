import json
import unittest
from copy import deepcopy
from unittest.mock import patch

import backend.app as api


class DashboardWorkflowTests(unittest.TestCase):
    def test_incomplete_attendance_identifies_module_and_session_date(self):
        with patch.object(
            api,
            "query",
            return_value=[{
                "module_id": 8,
                "code": "ITLSE801",
                "total_sessions": 1,
                "marked": 0,
                "attended": 0,
                "missing_entries": "ITLSE801 on 2026-12-19",
            }],
        ):
            with self.assertRaisesRegex(
                ValueError,
                r"1 attendance entry is missing: ITLSE801 on 2026-12-19",
            ):
                api.attendance_percent(22)

    def test_input_changes_invalidate_unapproved_predictions_only(self):
        with patch.object(api, "execute") as execute:
            api.stale_predictions(12)

        sql, args = execute.call_args.args
        self.assertIn("'PENDING','CONFIRMED'", sql)
        self.assertNotIn("PUBLISHED", sql)
        self.assertEqual(args, (12,))

    def test_student_directory_includes_students_without_a_current_prediction(self):
        source_rows = [
            {"id": 1, "reg_no": "STU-001", "department": "Information Technology", "prediction_status": "STALE"},
            {"id": 2, "reg_no": "STU-002", "department": "Information Technology", "prediction_status": "CONFIRMED"},
            {"id": 3, "reg_no": "STU-003", "department": "Information Technology", "prediction_status": None},
        ]

        summary = {
            "readiness": "Ready",
            "semester_1_average": 72.5,
            "semester_2_average": 81.0,
            "semester_summary_status": "VALIDATED",
        }
        with patch.object(api, "query", return_value=source_rows) as query, patch.object(
            api, "student_semester_summary", return_value=summary
        ):
            rows = api.student_dashboard_rows()

        self.assertEqual([row["reg_no"] for row in rows], ["STU-001", "STU-002", "STU-003"])
        self.assertEqual([row["prediction_status"] for row in rows], ["STALE", "CONFIRMED", "NOT RUN"])
        self.assertTrue(all(row["readiness"] == "Ready" for row in rows))
        self.assertTrue(all(row["semester_summary_status"] == "VALIDATED" for row in rows))
        self.assertEqual(rows[0]["semester_1_average"], 72.5)
        sql = query.call_args[0][0]
        self.assertIn("LEFT JOIN predictions", sql)
        self.assertIn("MAX(p2.id)", sql)
        self.assertIn("u.department", sql)

    def test_admin_dashboard_separates_students_and_prioritizes_predictions(self):
        student = {
            "id": 3,
            "reg_no": "26RP0001",
            "level": 8,
            "repeats": 0,
            "reassessments": 0,
            "department": "Information Technology",
            "prediction_status": "NOT RUN",
        }
        client = api.app.test_client()

        with patch.object(api, "current_user", return_value={"id": 8, "role": "admin"}), patch.object(
            api, "student_dashboard_rows", return_value=[student]
        ), patch.object(api, "prediction_rows", return_value=[]), patch.object(
            api, "mark_rows", return_value=[]
        ), patch.object(api, "query", return_value=[]), patch.object(
            api, "department_names", return_value=[]
        ), patch.object(api, "get_model", return_value={"metadata": {}}):
            response = client.get("/")

        self.assertEqual(response.status_code, 200)
        blocks = response.get_json()["blocks"]
        titles = [block[0] for block in blocks]
        self.assertLess(titles.index("Predictions and approval"), titles.index("HoD-forwarded marks"))
        students = next(block for block in blocks if block[0] == "Students")
        self.assertEqual(
            list(students[1][0]),
            ["reg_no", "level", "repeats", "reassessments", "department", "action"],
        )
        self.assertEqual(students[1][0]["department"], "Information Technology")
        self.assertEqual(students[1][0]["action"][0]["label"], "Run prediction")
        self.assertEqual(students[2]["label"], "Run batch predictions")

    def test_model_loader_normalizes_startup_metadata(self):
        model = api.get_model()
        metadata = model["metadata"]

        self.assertEqual(model["model_version"], metadata["model_version"])
        self.assertTrue(metadata["algorithm"])
        self.assertTrue(metadata["evaluation_date"])
        self.assertEqual(metadata["feature_schema"], api.FEATURES)
        self.assertTrue(metadata["test_metrics"])

    def test_prediction_is_stale_when_model_version_changes(self):
        prediction = {"student_id": 3, "model_version": "v1", "input_hash": "old"}

        with patch.object(api, "get_model", return_value={"model_version": "v2"}), patch.object(
            api, "student_features"
        ) as student_features:
            reason = api.prediction_staleness_reason(prediction)

        self.assertIn("Prediction used model v1", reason)
        self.assertIn("active model is v2", reason)
        student_features.assert_not_called()

    def test_prediction_is_stale_when_student_inputs_change(self):
        prediction = {"student_id": 3, "model_version": "v1", "input_hash": "saved-hash"}

        with patch.object(api, "get_model", return_value={"model_version": "v1"}), patch.object(
            api, "student_features", return_value=({}, {}, "current-hash")
        ):
            reason = api.prediction_staleness_reason(prediction)

        self.assertIn("changed after this prediction", reason)

    def test_latest_prediction_displays_model_version_and_staleness_warning(self):
        score_json = json.dumps({"PROMOTED": 0.25, "REPEAT": 0.69, "REVIEW": 0.06})
        source_row = {
            "id": 9,
            "student_id": 3,
            "reg_no": "STU-003",
            "model_version": "v0",
            "model_outcome": "REPEAT",
            "class_scores": score_json,
            "status": "STALE",
            "official_decision": None,
            "review_note": None,
            "registrar_confirmation": None,
            "admin_approval": None,
        }

        with patch.object(api, "query", side_effect=[[source_row], source_row]), patch.object(
            api, "prediction_staleness_reason", return_value="Prediction used model v0; active model is v1."
        ), patch.object(api, "prediction_module_rows", return_value=[]):
            rows = api.prediction_rows("admin")

        self.assertEqual(rows[0]["class_scores"][0], {"label": "REPEAT", "score": 0.69})
        self.assertEqual(rows[0]["model_version"], "v0")
        self.assertEqual(rows[0]["prediction_freshness"], "STALE")
        self.assertIn("active model is v1", rows[0]["staleness_warning"])
        self.assertEqual(rows[0]["action"][0]["path"], "/predictions/run")

    def test_outdated_pending_prediction_is_persisted_as_stale(self):
        prediction = {
            "id": 11,
            "student_id": 3,
            "reg_no": "STU-003",
            "model_version": "v0",
            "model_outcome": "REPEAT",
            "class_scores": json.dumps({"PROMOTED": 0.25, "REPEAT": 0.69, "REVIEW": 0.06}),
            "status": "PENDING",
            "official_decision": None,
            "review_note": None,
            "registrar_confirmation": None,
            "admin_approval": None,
        }

        with patch.object(api, "query", side_effect=[[deepcopy(prediction)], deepcopy(prediction)]), patch.object(
            api, "prediction_staleness_reason", return_value="Prediction used model v0; active model is v1."
        ), patch.object(api, "prediction_module_rows", return_value=[]), patch.object(api, "execute") as execute:
            rows = api.prediction_rows("registrar")

        self.assertEqual(rows[0]["status"], "STALE")
        self.assertEqual(rows[0]["prediction_freshness"], "STALE")
        self.assertEqual(rows[0]["action"][0]["path"], "/predictions/run")
        execute.assert_called_once_with("UPDATE predictions SET status='STALE' WHERE id=%s", (11,))

    def test_review_actions_follow_registrar_and_admin_status_gates(self):
        prediction = {
            "id": 9,
            "student_id": 3,
            "reg_no": "STU-003",
            "model_outcome": "REPEAT",
            "class_scores": json.dumps({"PROMOTED": 0.25, "REPEAT": 0.69, "REVIEW": 0.06}),
            "status": "PENDING",
            "official_decision": None,
            "review_note": None,
            "registrar_confirmation": None,
            "admin_approval": None,
        }

        with patch.object(api, "query", side_effect=[[deepcopy(prediction)], deepcopy(prediction)]), patch.object(
            api, "prediction_staleness_reason", return_value=None
        ), patch.object(api, "prediction_module_rows", return_value=[]):
            registrar_rows = api.prediction_rows("registrar")
        self.assertEqual(
            [action["path"] for action in registrar_rows[0]["action"]],
            ["/predictions/review", "/predictions/review"],
        )
        self.assertEqual(
            [action["label"] for action in registrar_rows[0]["action"]],
            ["Confirm recommendation", "Return recommendation"],
        )
        self.assertTrue(all(action["fields"] == ["review_note"] for action in registrar_rows[0]["action"]))

        confirmed = deepcopy(prediction)
        confirmed["status"] = "CONFIRMED"
        with patch.object(api, "query", side_effect=[[deepcopy(confirmed)], deepcopy(confirmed)]), patch.object(
            api, "prediction_staleness_reason", return_value=None
        ), patch.object(api, "prediction_module_rows", return_value=[]):
            admin_rows = api.prediction_rows("admin")
        self.assertEqual(
            [action["path"] for action in admin_rows[0]["action"]],
            ["/predictions/approve", "/predictions/return"],
        )

    def test_unrun_prediction_rows_show_readiness_and_run_action(self):
        source_row = {
            "id": None,
            "student_id": 3,
            "reg_no": "STU-003",
            "model_version": None,
            "model_outcome": None,
            "class_scores": None,
            "status": None,
            "official_decision": None,
            "review_note": None,
            "registrar_confirmation": None,
            "admin_approval": None,
        }

        with patch.object(api, "query", return_value=[source_row]), patch.object(
            api, "readiness", return_value="Blocked: marks are not HoD-forwarded"
        ):
            rows = api.prediction_rows("registrar")

        self.assertEqual(rows[0]["readiness"], "Blocked: marks are not HoD-forwarded")
        self.assertEqual(rows[0]["action"][0]["path"], "/predictions/run")

    def test_prediction_review_includes_every_saved_module_mark_and_default_decision(self):
        prediction = {
            "id": 9,
            "student_id": 3,
            "reg_no": "STU-003",
            "model_version": "v1",
            "model_outcome": "REPEAT",
            "class_scores": json.dumps({"PROMOTED": 0.25, "REPEAT": 0.69, "REVIEW": 0.06}),
            "status": "PENDING",
            "official_decision": None,
            "review_note": None,
            "registrar_confirmation": "registrar · 2026-12-19 10:00",
            "admin_approval": None,
        }
        full_prediction = {
            **prediction,
            "input_snapshot": json.dumps({
                "marks": [
                    {"module_id": 7, "cat": 30, "sa": 35, "status": "FORWARDED"},
                    {"module_id": 8, "cat": 20, "sa": 25, "status": "FORWARDED"},
                ],
                "attendance_records": [
                    {"module_id": 7, "status": "PRESENT"},
                    {"module_id": 7, "status": "LATE"},
                    {"module_id": 7, "status": "ABSENT"},
                    {"module_id": 8, "status": "ABSENT"},
                ],
            }),
        }
        modules = [
            {"id": 7, "code": "MOD-7", "title": "Module Seven"},
            {"id": 8, "code": "MOD-8", "title": "Module Eight"},
        ]

        def fake_query(sql, args=(), one=False):
            if "FROM students s" in sql and "LEFT JOIN predictions" in sql:
                return [deepcopy(prediction)]
            if "SELECT * FROM predictions WHERE id=%s" in sql:
                return deepcopy(full_prediction)
            if "FROM modules WHERE id IN" in sql:
                self.assertEqual(args, (7, 8))
                return modules
            raise AssertionError(f"Unexpected query: {sql}")

        with patch.object(api, "query", side_effect=fake_query), patch.object(
            api, "prediction_staleness_reason", return_value=None
        ):
            registrar_rows = api.prediction_rows("registrar")

            self.assertEqual(registrar_rows[0]["reg_no"], "STU-003")
            self.assertEqual([mark["module_code"] for mark in registrar_rows[0]["module_marks"]], ["MOD-7", "MOD-8"])
            self.assertEqual(registrar_rows[0]["module_marks"][0]["final_mark"], 65.0)
            self.assertEqual(registrar_rows[0]["module_marks"][0]["attendance"], "2/3 (66.67%)")
            self.assertEqual(registrar_rows[0]["module_marks"][1]["attendance"], "0/1 (0.0%)")
            self.assertEqual(registrar_rows[0]["action"][0]["path"], "/predictions/review")

            prediction["status"] = "CONFIRMED"
            full_prediction["status"] = "CONFIRMED"
            admin_rows = api.prediction_rows("admin")

        self.assertEqual(admin_rows[0]["action"][0]["defaults"]["official_decision"], "REPEAT")

    def test_registrar_confirmation_then_admin_approval_and_role_restrictions(self):
        prediction = {
            "id": 9,
            "student_id": 3,
            "status": "PENDING",
            "registrar_confirmed_by": None,
        }
        active_user = {"id": 11, "role": "registrar"}
        client = api.app.test_client()
        statements = []

        def fake_query(sql, args=(), one=False):
            return deepcopy(prediction)

        def fake_execute(sql, args=()):
            statements.append((sql, args))
            if "SET status='CONFIRMED'" in sql:
                prediction.update(status="CONFIRMED", registrar_confirmed_by=args[0])
            elif "SET status='PUBLISHED'" in sql:
                prediction.update(status="PUBLISHED", official_decision=args[0])

        with client.session_transaction() as state:
            state["csrf"] = "test-csrf"
        with patch.object(api, "current_user", side_effect=lambda: deepcopy(active_user)), patch.object(
            api, "query", side_effect=fake_query
        ), patch.object(api, "execute", side_effect=fake_execute), patch.object(
            api, "prediction_staleness_reason", return_value=None
        ), patch.object(api, "audit"):
            confirmed = client.post("/predictions/review", data={
                "csrf": "test-csrf",
                "prediction_id": "9",
                "decision": "CONFIRM",
                "review_note": "Verified against submitted marks",
            })
            self.assertEqual(confirmed.status_code, 200)
            self.assertTrue(confirmed.get_json()["ok"])
            self.assertEqual(prediction["status"], "CONFIRMED")
            self.assertEqual(prediction["registrar_confirmed_by"], 11)

            active_user.update(id=8, role="admin")
            published = client.post("/predictions/approve", data={
                "csrf": "test-csrf",
                "prediction_id": "9",
                "official_decision": "REPEAT",
                "review_note": "Repeat the failed module",
            })
            self.assertEqual(published.status_code, 200)
            self.assertTrue(published.get_json()["ok"])
            self.assertEqual(prediction["status"], "PUBLISHED")
            self.assertEqual(prediction["official_decision"], "REPEAT")

            active_user.update(id=11, role="registrar")
            forbidden_approval = client.post("/predictions/approve", data={
                "csrf": "test-csrf",
                "prediction_id": "9",
                "official_decision": "PROMOTED",
                "review_note": "Unauthorized",
            })
            self.assertEqual(forbidden_approval.status_code, 403)

            active_user.update(id=8, role="admin")
            forbidden_confirmation = client.post("/predictions/review", data={
                "csrf": "test-csrf",
                "prediction_id": "9",
                "decision": "CONFIRM",
                "review_note": "Unauthorized",
            })
            self.assertEqual(forbidden_confirmation.status_code, 403)

        self.assertEqual(len(statements), 2)

    def test_admin_approval_uses_model_outcome_when_decision_is_omitted(self):
        prediction = {
            "id": 29,
            "status": "CONFIRMED",
            "registrar_confirmed_by": 11,
            "model_outcome": "PROMOTED",
        }
        client = api.app.test_client()
        with client.session_transaction() as state:
            state["csrf"] = "test-csrf"
        with patch.object(api, "current_user", return_value={"id": 8, "role": "admin"}), patch.object(
            api, "query", return_value=prediction
        ), patch.object(api, "prediction_staleness_reason", return_value=None), patch.object(
            api, "execute"
        ) as execute:
            response = client.post(
                "/predictions/approve",
                data={"csrf": "test-csrf", "prediction_id": "29", "review_note": "Verified"},
            )

        self.assertEqual(response.status_code, 200)
        self.assertTrue(response.get_json()["ok"])
        approval = next(call for call in execute.call_args_list if "SET status='PUBLISHED'" in call.args[0])
        self.assertEqual(approval.args[1][0], "PROMOTED")

    def test_prediction_run_returns_summary_and_audits_without_raw_score_json(self):
        class Model:
            classes_ = ["PROMOTED", "REPEAT", "REVIEW"]

            def predict(self, frame):
                return ["REPEAT"]

            def predict_proba(self, frame):
                return [[0.25, 0.69, 0.06]]

        def fake_query(sql, args=(), one=False):
            if "SELECT user_id FROM students ORDER BY user_id" in sql:
                return [{"user_id": 3}]
            if "SELECT user_id,reg_no FROM students" in sql:
                return [{"user_id": 3, "reg_no": "STU-003"}]
            raise AssertionError(f"Unexpected query: {sql}")

        client = api.app.test_client()
        with client.session_transaction() as state:
            state["csrf"] = "test-csrf"
        with patch.object(api, "current_user", return_value={"id": 8, "role": "registrar"}), patch.object(
            api, "query", side_effect=fake_query
        ), patch.object(
            api, "get_model", return_value={"model": Model(), "version": "test-version", "model_version": "test-version"}
        ), patch.object(
            api, "student_features", return_value=({feature: 0 for feature in api.FEATURES}, {}, "hash")
        ), patch.object(api, "stale_predictions"), patch.object(api, "execute") as execute, patch.object(
            api, "audit"
        ) as audit:
            response = client.post("/predictions/run", data={"csrf": "test-csrf", "student_id": "ALL"})

        self.assertEqual(response.status_code, 200)
        message = response.get_json()["msg"]
        self.assertIn("1 scored", message)
        self.assertIn("class scores are shown in the dashboard", message)
        self.assertNotIn("[{", message)
        audit.assert_any_call(8, "Prediction batch: 1 scored; 0 not scored")
        insert = next(call.args[1] for call in execute.call_args_list if call.args[0].startswith("INSERT INTO predictions"))
        self.assertEqual(insert[5], "test-version")

    def test_prediction_batch_with_no_ready_students_returns_actionable_error_without_http_400(self):
        def fake_query(sql, args=(), one=False):
            if "SELECT user_id FROM students ORDER BY user_id" in sql:
                return [{"user_id": 3}, {"user_id": 4}]
            if "SELECT user_id,reg_no FROM students" in sql:
                return [{"user_id": 3, "reg_no": "STU-003"}, {"user_id": 4, "reg_no": "STU-004"}]
            raise AssertionError(f"Unexpected query: {sql}")

        client = api.app.test_client()
        with client.session_transaction() as state:
            state["csrf"] = "test-csrf"
        with patch.object(api, "current_user", return_value={"id": 8, "role": "registrar"}), patch.object(
            api, "query", side_effect=fake_query
        ), patch.object(
            api, "get_model", return_value={"model": object(), "model_version": "v1"}
        ), patch.object(
            api, "student_features", side_effect=ValueError("attendance is incomplete")
        ), patch.object(api, "audit"):
            response = client.post("/predictions/run", data={"csrf": "test-csrf", "student_id": "ALL"})

        self.assertEqual(response.status_code, 200)
        self.assertFalse(response.get_json()["ok"])
        self.assertIn("0 scored", response.get_json()["msg"])
        self.assertIn("STU-003 - attendance is incomplete", response.get_json()["msg"])
        self.assertIn("STU-004 - attendance is incomplete", response.get_json()["msg"])

    def test_published_student_view_hides_model_output_and_shows_official_results(self):
        student = {"user_id": 12, "level": 1, "department": "Information Technology"}
        published = {
            "id": 40,
            "decision": "REPEAT",
            "published_at": "2026-12-19 10:00:00",
            "official_reason": "Repeat the failed module",
            "input_snapshot": json.dumps({"marks": [{"module_id": 7}]}),
        }
        module_mark = {
            "module_code": "MOD-7",
            "module_title": "Module Seven",
            "academic_year": "2026/2027",
            "source_module_id": 7,
            "semester": 1,
            "credits": 15,
            "cat": 20,
            "sa": 20,
            "final_mark": 40,
            "attendance_sessions": 4,
            "present_sessions": 3,
            "late_sessions": 1,
            "absent_sessions": 0,
            "attendance_rate": 100.0,
            "result_status": "FORWARDED",
        }

        def fake_query(sql, args=(), one=False):
            if "FROM students WHERE user_id=%s" in sql:
                return student
            if "FROM modules m WHERE m.department=%s" in sql:
                return []
            if "FROM enrollments e JOIN modules m" in sql:
                return []
            if "FROM predictions" in sql and "admin_approved_at IS NOT NULL" in sql:
                self.assertIn("registrar_confirmed_at IS NOT NULL", sql)
                self.assertIn("published_at IS NOT NULL", sql)
                return published
            if "FROM results r JOIN enrollments e" in sql:
                return [module_mark]
            raise AssertionError(f"Unexpected query: {sql}")

        client = api.app.test_client()
        with patch.object(api, "current_user", return_value={"id": 12, "role": "student", "department": "Information Technology"}), patch.object(
            api, "query", side_effect=fake_query
        ):
            response = client.get("/")

        self.assertEqual(response.status_code, 200)
        payload = response.get_json()
        blocks = {block[0]: block[1] for block in payload["blocks"]}
        self.assertNotIn("model_metadata", payload)
        self.assertFalse(any("model recommendation" in title.lower() for title in blocks))
        visible_fields = {key for rows in blocks.values() for row in rows for key in row}
        self.assertTrue(visible_fields.isdisjoint({"model_version", "model_outcome", "class_scores"}))
        official_title = next(title for title in blocks if title.startswith("Published official decision:"))
        self.assertEqual(blocks[official_title][0]["official_reason"], "Repeat the failed module")
        self.assertEqual(blocks["Published module results"][0]["module_code"], "MOD-7")
        self.assertEqual(blocks["Published module results"][0]["attendance_rate"], 100.0)
        self.assertEqual(blocks["Published module results"][0]["official_decision"], "REPEAT")

    def test_student_without_publication_sees_progress_and_prediction_blocker(self):
        student = {"user_id": 12, "level": 1, "department": "Information Technology"}
        registrations = [
            {"code": "MOD-1", "title": "Module One", "credits": 15, "semester": 1, "mark_status": "SUBMITTED"},
            {"code": "MOD-2", "title": "Module Two", "credits": 15, "semester": 1, "mark_status": "FORWARDED"},
        ]

        def fake_query(sql, args=(), one=False):
            if "FROM students WHERE user_id=%s" in sql:
                return student
            if "FROM modules m WHERE m.department=%s" in sql:
                return []
            if "FROM enrollments e JOIN modules m" in sql:
                self.assertIn("r.status AS mark_status", sql)
                return registrations
            if "FROM predictions" in sql and "admin_approved_at IS NOT NULL" in sql:
                self.assertIn("registrar_confirmed_at IS NOT NULL", sql)
                self.assertIn("published_at IS NOT NULL", sql)
                return None
            raise AssertionError(f"Unexpected query: {sql}")

        client = api.app.test_client()
        with patch.object(api, "current_user", return_value={"id": 12, "role": "student", "department": "Information Technology"}), patch.object(
            api, "query", side_effect=fake_query
        ), patch.object(
            api, "readiness", return_value="Blocked: MOD-1 marks are not HoD-forwarded (status: SUBMITTED)"
        ):
            response = client.get("/")

        self.assertEqual(response.status_code, 200)
        blocks = {block[0]: block[1] for block in response.get_json()["blocks"]}
        pending = blocks["Results pending publication"][0]
        self.assertEqual(pending["registered_modules"], 2)
        self.assertIn("MOD-1 marks are not HoD-forwarded", pending["academic_readiness"])
        self.assertEqual([row["mark_status"] for row in blocks["My registrations"]], ["SUBMITTED", "FORWARDED"])
        self.assertNotIn("Published official decision: PROMOTED", blocks)

    def test_admin_and_registrar_receive_active_metadata_but_student_does_not(self):
        metadata = {
            "model_version": "v1",
            "algorithm": "gradient_boosting",
            "evaluation_date": "2026-12-19",
            "feature_schema": api.FEATURES,
            "test_metrics": {"accuracy": 0.97},
        }
        client = api.app.test_client()

        for role in ("admin", "registrar"):
            user = {"id": 8, "role": role, "department": "Information Technology"}
            with patch.object(api, "current_user", return_value=user), patch.object(
                api, "student_dashboard_rows", return_value=[]
            ), patch.object(api, "prediction_rows", return_value=[]), patch.object(
                api, "mark_rows", return_value=[]
            ), patch.object(api, "query", return_value=[]), patch.object(
                api, "department_names", return_value=[]
            ), patch.object(api, "get_model", return_value={"metadata": metadata}):
                response = client.get("/")

            self.assertEqual(response.status_code, 200)
            payload = response.get_json()
            self.assertEqual(payload["model_metadata"], metadata)
            if role == "registrar":
                batch = next(block[2] for block in payload["blocks"] if block[0] == "Predictions for Registrar review")
                self.assertEqual(batch["path"], "/predictions/run")
                self.assertEqual(batch["label"], "Run batch predictions")


if __name__ == "__main__":
    unittest.main()
