import json
import unittest

from backend.app import normalize_class_scores, repeat_module_rows, snapshot_module_ids


class NormalizeClassScoresTests(unittest.TestCase):
    def test_normalizes_current_json_class_scores(self):
        scores = normalize_class_scores(json.dumps({
            "PROMOTED": 0.25,
            "REPEAT": 0.69,
            "REVIEW": 0.06,
        }))

        self.assertEqual(
            scores,
            [
                {"label": "REPEAT", "score": 0.69},
                {"label": "PROMOTED", "score": 0.25},
                {"label": "REVIEW", "score": 0.06},
            ],
        )

    def test_reads_scores_wrapped_by_legacy_migration(self):
        scores = normalize_class_scores({
            "legacy_scores": "PROMOTED 0.82, REPEAT 0.18, REVIEW 0.00",
        })

        self.assertEqual(
            [score["label"] for score in scores],
            ["PROMOTED", "REPEAT", "REVIEW"],
        )
        self.assertEqual([score["score"] for score in scores], [0.82, 0.18, 0.0])

    def test_rejects_incomplete_or_invalid_scores(self):
        with self.assertRaisesRegex(ValueError, "all expected outcomes"):
            normalize_class_scores({"PROMOTED": 0.5})
        with self.assertRaisesRegex(ValueError, "outside 0"):
            normalize_class_scores({
                "PROMOTED": 1.2,
                "REPEAT": 0.0,
                "REVIEW": 0.0,
            })

    def test_repeat_decision_identifies_only_low_scoring_published_modules(self):
        snapshot = {
            "marks": [
                {"module_id": 7, "cat": 20, "sa": 20},
                {"module_id": 8, "cat": 30, "sa": 35},
            ],
        }
        module_ids = snapshot_module_ids(json.dumps(snapshot))
        repeat_rows = repeat_module_rows([
            {"source_module_id": 7, "module_code": "MOD-7", "module_title": "Module Seven", "final_mark": 40},
            {"source_module_id": 8, "module_code": "MOD-8", "module_title": "Module Eight", "final_mark": 65},
            {"source_module_id": 9, "module_code": "OLD-9", "module_title": "Old Module", "final_mark": 20},
        ], module_ids)

        self.assertEqual([row["module_code"] for row in repeat_rows], ["MOD-7"])
        self.assertIn("Registrar must confirm", repeat_rows[0]["repeat_reason"])

    def test_missing_snapshot_reports_registrar_review_instead_of_guessing(self):
        self.assertIsNone(snapshot_module_ids("{invalid json"))
        row = repeat_module_rows([], None)[0]
        self.assertIn("Unable to identify", row["module_title"])


if __name__ == "__main__":
    unittest.main()
