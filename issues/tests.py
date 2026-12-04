# Run with: python manage.py test
# API tests use temp JSON files so the real ones aren't changed.
import json
import shutil
import tempfile
from pathlib import Path

from django.test import SimpleTestCase, override_settings

from issues.models import (
    BaseEntity,
    CriticalIssue,
    Issue,
    LowPriorityIssue,
    Reporter,
)

REPORTER = {"id": 1, "name": "Asha Rao", "email": "asha@example.com", "team": "backend"}
ISSUE = {
    "id": 1,
    "title": "Login button not working on mobile",
    "description": "Users on iOS 17 cannot tap the login button",
    "status": "open",
    "priority": "critical",
    "reporter_id": 1,
}


# model class tests

class ModelClassTests(SimpleTestCase):
    def test_base_entity_is_abstract(self):
        with self.assertRaises(TypeError):
            BaseEntity()

    def test_reporter_validation(self):
        Reporter(1, "Asha", "asha@example.com", "backend").validate()  # no error
        with self.assertRaisesMessage(ValueError, "Name cannot be empty"):
            Reporter(1, "", "asha@example.com", "backend").validate()
        with self.assertRaisesMessage(ValueError, "Invalid email"):
            Reporter(1, "Asha", "no-at-sign", "backend").validate()

    def test_issue_validation(self):
        with self.assertRaisesMessage(ValueError, "Title cannot be empty"):
            Issue(1, "", "d", "open", "high", 1).validate()
        with self.assertRaises(ValueError):
            Issue(1, "t", "d", "done", "high", 1).validate()
        with self.assertRaises(ValueError):
            Issue(1, "t", "d", "open", "urgent", 1).validate()

    def test_describe_is_overridden(self):
        self.assertEqual(Issue(1, "Bug", "d", "open", "high", 1).describe(), "Bug [high]")
        self.assertEqual(
            CriticalIssue(1, "Bug", "d", "open", "critical", 1).describe(),
            "[URGENT] Bug — needs immediate attention",
        )
        self.assertEqual(
            LowPriorityIssue(1, "Bug", "d", "open", "low", 1).describe(),
            "Bug — low priority, handle when free",
        )

    def test_to_dict(self):
        r = Reporter(1, "Asha", "asha@example.com", "backend")
        self.assertEqual(r.to_dict(), {"id": 1, "name": "Asha", "email": "asha@example.com", "team": "backend"})


# API tests

class ApiTestCase(SimpleTestCase):
    def setUp(self):
        self.tmp = Path(tempfile.mkdtemp())
        (self.tmp / "issues.json").write_text("[]")
        (self.tmp / "reporters.json").write_text("[]")
        self.override = override_settings(
            ISSUES_FILE=self.tmp / "issues.json",
            REPORTERS_FILE=self.tmp / "reporters.json",
        )
        self.override.enable()

    def tearDown(self):
        self.override.disable()
        shutil.rmtree(self.tmp)

    def post(self, url, data):
        body = data if isinstance(data, str) else json.dumps(data)
        return self.client.post(url, body, content_type="application/json")

    def add_reporter(self, **changes):
        return self.post("/api/reporters/", {**REPORTER, **changes})

    def add_issue(self, **changes):
        return self.post("/api/issues/", {**ISSUE, **changes})


class ReporterApiTests(ApiTestCase):
    def test_create_reporter_201(self):
        res = self.add_reporter()
        self.assertEqual(res.status_code, 201)
        self.assertEqual(res.json(), REPORTER)
        # check it was saved
        saved = json.loads((self.tmp / "reporters.json").read_text())
        self.assertEqual(saved, [REPORTER])

    def test_create_reporter_empty_name_400(self):
        res = self.add_reporter(name="")
        self.assertEqual(res.status_code, 400)
        self.assertEqual(res.json(), {"error": "Name cannot be empty"})

    def test_create_reporter_bad_email_400(self):
        res = self.add_reporter(email="asha.example.com")
        self.assertEqual(res.status_code, 400)
        self.assertEqual(res.json(), {"error": "Invalid email"})

    def test_create_reporter_missing_field_400(self):
        res = self.post("/api/reporters/", {"id": 1, "name": "Asha"})
        self.assertEqual(res.status_code, 400)
        self.assertIn("Missing field", res.json()["error"])

    def test_create_reporter_bad_json_400(self):
        res = self.post("/api/reporters/", "{not json")
        self.assertEqual(res.status_code, 400)
        self.assertEqual(res.json(), {"error": "Invalid JSON body"})

    def test_create_reporter_non_integer_id_400(self):
        res = self.add_reporter(id="abc")
        self.assertEqual(res.status_code, 400)
        self.assertEqual(res.json(), {"error": "id must be an integer"})

    def test_create_reporter_duplicate_id_400(self):
        self.add_reporter()
        res = self.add_reporter(name="Someone Else")
        self.assertEqual(res.status_code, 400)
        self.assertEqual(res.json(), {"error": "Reporter with id 1 already exists"})

    def test_get_all_reporters_200(self):
        self.add_reporter()
        self.add_reporter(id=2, name="Ben", email="ben@example.com")
        res = self.client.get("/api/reporters/")
        self.assertEqual(res.status_code, 200)
        self.assertEqual(len(res.json()), 2)

    def test_get_all_reporters_empty_200(self):
        res = self.client.get("/api/reporters/")
        self.assertEqual(res.status_code, 200)
        self.assertEqual(res.json(), [])

    def test_get_reporter_by_id_200(self):
        self.add_reporter()
        res = self.client.get("/api/reporters/?id=1")
        self.assertEqual(res.status_code, 200)
        self.assertEqual(res.json(), REPORTER)

    def test_get_reporter_not_found_404(self):
        res = self.client.get("/api/reporters/?id=99")
        self.assertEqual(res.status_code, 404)
        self.assertEqual(res.json(), {"error": "Reporter not found"})

    def test_get_reporter_bad_id_400(self):
        res = self.client.get("/api/reporters/?id=abc")
        self.assertEqual(res.status_code, 400)

    def test_method_not_allowed_405(self):
        res = self.client.delete("/api/reporters/")
        self.assertEqual(res.status_code, 405)


class IssueApiTests(ApiTestCase):
    def setUp(self):
        super().setUp()
        self.add_reporter()

    def test_create_critical_issue_201_matches_brief(self):
        res = self.add_issue()
        self.assertEqual(res.status_code, 201)
        body = res.json()
        self.assertIn("created_at", body)
        body.pop("created_at")
        self.assertEqual(body, {
            **ISSUE,
            "message": "[URGENT] Login button not working on mobile — needs immediate attention",
        })
        # message should not be saved
        saved = json.loads((self.tmp / "issues.json").read_text())
        self.assertEqual(len(saved), 1)
        self.assertNotIn("message", saved[0])

    def test_create_low_issue_uses_low_subclass(self):
        res = self.add_issue(priority="low", title="Typo")
        self.assertEqual(res.status_code, 201)
        self.assertEqual(res.json()["message"], "Typo — low priority, handle when free")

    def test_create_medium_and_high_use_base_class(self):
        res = self.add_issue(priority="medium", title="Slow page")
        self.assertEqual(res.json()["message"], "Slow page [medium]")
        res = self.add_issue(id=2, priority="high", title="Crash")
        self.assertEqual(res.json()["message"], "Crash [high]")

    def test_create_issue_empty_title_400(self):
        res = self.add_issue(title="")
        self.assertEqual(res.status_code, 400)
        self.assertEqual(res.json(), {"error": "Title cannot be empty"})

    def test_create_issue_bad_status_400(self):
        res = self.add_issue(status="done")
        self.assertEqual(res.status_code, 400)
        self.assertIn("Status must be one of", res.json()["error"])

    def test_create_issue_bad_priority_400(self):
        res = self.add_issue(priority="urgent")
        self.assertEqual(res.status_code, 400)
        self.assertIn("Priority must be one of", res.json()["error"])

    def test_create_issue_unknown_reporter_400(self):
        res = self.add_issue(reporter_id=42)
        self.assertEqual(res.status_code, 400)
        self.assertEqual(res.json(), {"error": "Reporter with id 42 does not exist"})

    def test_create_issue_duplicate_id_400(self):
        self.add_issue()
        res = self.add_issue()
        self.assertEqual(res.status_code, 400)
        self.assertEqual(res.json(), {"error": "Issue with id 1 already exists"})

    def test_create_issue_missing_field_400(self):
        res = self.post("/api/issues/", {"id": 1, "title": "x"})
        self.assertEqual(res.status_code, 400)
        self.assertIn("Missing field", res.json()["error"])

    def test_create_issue_bad_json_400(self):
        res = self.post("/api/issues/", "oops")
        self.assertEqual(res.status_code, 400)
        self.assertEqual(res.json(), {"error": "Invalid JSON body"})

    def test_get_all_issues_200(self):
        self.add_issue()
        self.add_issue(id=2, status="resolved")
        res = self.client.get("/api/issues/")
        self.assertEqual(res.status_code, 200)
        self.assertEqual(len(res.json()), 2)

    def test_get_issue_by_id_200(self):
        self.add_issue()
        res = self.client.get("/api/issues/?id=1")
        self.assertEqual(res.status_code, 200)
        self.assertEqual(res.json()["title"], ISSUE["title"])

    def test_get_issue_not_found_404(self):
        res = self.client.get("/api/issues/?id=99")
        self.assertEqual(res.status_code, 404)
        self.assertEqual(res.json(), {"error": "Issue not found"})

    def test_get_issue_bad_id_400(self):
        res = self.client.get("/api/issues/?id=abc")
        self.assertEqual(res.status_code, 400)
        self.assertEqual(res.json(), {"error": "id must be an integer"})

    def test_filter_by_status_200(self):
        self.add_issue(id=1, status="open")
        self.add_issue(id=2, status="resolved")
        self.add_issue(id=3, status="open")
        res = self.client.get("/api/issues/?status=open")
        self.assertEqual(res.status_code, 200)
        self.assertEqual([i["id"] for i in res.json()], [1, 3])

    def test_filter_by_status_no_matches_200(self):
        self.add_issue()
        res = self.client.get("/api/issues/?status=closed")
        self.assertEqual(res.status_code, 200)
        self.assertEqual(res.json(), [])

    def test_filter_by_invalid_status_400(self):
        res = self.client.get("/api/issues/?status=banana")
        self.assertEqual(res.status_code, 400)
