"""R1.1 feature tests: gradebook export, completion rules, bulk enrollment,
AI summaries, MFA, usage dashboard and admin audit."""

from __future__ import annotations

from fastapi.testclient import TestClient

from app.modules.demo import constants as ids
from app.modules.mfa.service import generate_totp
from tests.conftest import issue_session


def _owner(client: TestClient) -> dict[str, str]:
    return issue_session(client, ids.USER_OWNER)


# ---------------------------------------------------------------- B3: CSV export


def test_gradebook_export_requires_permission(
    client: TestClient, auth: dict[str, str], workspace_url: str
) -> None:
    response = client.get(
        f"{workspace_url}/courses/{ids.COURSE_FOUNDATIONS}/gradebook/export", headers=auth
    )
    assert response.status_code == 403


def test_gradebook_export_matches_gradebook(
    client: TestClient, workspace_url: str
) -> None:
    owner = _owner(client)
    response = client.get(
        f"{workspace_url}/courses/{ids.COURSE_FOUNDATIONS}/gradebook/export",
        headers=owner,
    )
    assert response.status_code == 200
    assert "text/csv" in response.headers["content-type"]
    assert "attachment" in response.headers["content-disposition"]
    lines = response.text.strip().splitlines()
    assert lines[0] == (
        "Student ID,Assessment ID,Assessment,Score,Max Score,Percent,Status,Computed At"
    )
    assert len(lines) == 2
    assert ids.USER_STUDENT in lines[1]
    assert "Baseline knowledge check" in lines[1]


def test_gradebook_export_empty_course(
    client: TestClient, workspace_url: str
) -> None:
    owner = _owner(client)
    response = client.get(
        f"{workspace_url}/courses/{ids.COURSE_DATA}/gradebook/export", headers=owner
    )
    assert response.status_code == 200
    assert len(response.text.strip().splitlines()) == 1


# ---------------------------------------------------------- B4: completion rules


def test_completion_rule_configuration_and_status(
    client: TestClient, auth: dict[str, str], workspace_url: str
) -> None:
    course_url = f"{workspace_url}/courses/{ids.COURSE_FOUNDATIONS}"
    owner = _owner(client)

    # No rule configured yet.
    current = client.get(f"{course_url}/completion-rule", headers=owner)
    assert current.status_code == 200
    assert current.json() is None

    # Student cannot configure rules.
    denied = client.post(
        f"{course_url}/completion-rule",
        headers=auth,
        json={"min_progress_pct": 0, "require_all_lessons": False},
    )
    assert denied.status_code == 403

    # Default strict evaluation: partial progress -> not completed.
    status = client.get(f"{course_url}/completion-status", headers=auth)
    assert status.status_code == 200
    assert status.json()["completed"] is False

    # Owner configures a lenient rule.
    configured = client.post(
        f"{course_url}/completion-rule",
        headers=owner,
        json={
            "min_progress_pct": 0,
            "require_all_lessons": False,
            "require_all_assessments": False,
        },
    )
    assert configured.status_code == 200, configured.text
    assert configured.json()["min_progress_pct"] == 0

    lenient = client.get(f"{course_url}/completion-status", headers=auth)
    assert lenient.json()["completed"] is True

    # A strict rule marks the learner incomplete again.
    client.post(
        f"{course_url}/completion-rule",
        headers=owner,
        json={
            "min_progress_pct": 100,
            "require_all_lessons": True,
            "require_all_assessments": True,
        },
    )
    strict = client.get(f"{course_url}/completion-status", headers=auth)
    assert strict.json()["completed"] is False
    assert strict.json()["reason"] == "progress_below_minimum"


# ------------------------------------------------ B5: bulk course enrollment CSV


def test_bulk_enrollment_preview_and_confirm(
    client: TestClient, auth: dict[str, str], workspace_url: str
) -> None:
    owner = _owner(client)
    course_url = f"{workspace_url}/courses/{ids.COURSE_FOUNDATIONS}"
    csv_text = (
        "email\n"
        "student@demo.test\n"       # already enrolled -> duplicate
        "aisha@demo.test\n"          # workspace member, not enrolled -> enroll
        "newperson@demo.test\n"      # unknown -> invitation
        "not-an-email\n"             # invalid
    )

    # Learners cannot run bulk enrollment.
    denied = client.post(
        f"{course_url}/enrollments/bulk/preview", headers=auth, json={"csv_text": csv_text}
    )
    assert denied.status_code == 403

    preview = client.post(
        f"{course_url}/enrollments/bulk/preview", headers=owner, json={"csv_text": csv_text}
    )
    assert preview.status_code == 200, preview.text
    body = preview.json()
    assert body["to_enroll"] == 1
    assert body["to_invite"] == 1
    assert body["duplicates"] == 1
    assert body["invalid"] == 1
    statuses = {(row["email"], row["status"]) for row in body["rows"]}
    assert ("student@demo.test", "duplicate") in statuses
    assert ("aisha@demo.test", "enroll") in statuses
    assert ("newperson@demo.test", "invite") in statuses
    assert ("not-an-email", "invalid") in statuses

    # Token is single-use and user-bound.
    token = body["preview_token"]
    confirm = client.post(
        f"{course_url}/enrollments/bulk/confirm",
        headers=owner,
        json={"preview_token": token},
    )
    assert confirm.status_code == 200, confirm.text
    result = confirm.json()
    assert result["enrolled"] == 1
    assert result["invited"] == 1
    assert result["skipped"] == 2

    # Reusing the token fails.
    reused = client.post(
        f"{course_url}/enrollments/bulk/confirm",
        headers=owner,
        json={"preview_token": token},
    )
    assert reused.status_code == 404

    # Aisha now has an active enrollment on the course.
    repository = client.app.state.container.repository
    enrollment = repository.get_enrollment(
        ids.WORKSPACE_ALPHA, ids.COURSE_FOUNDATIONS, ids.USER_SECOND_STUDENT
    )
    assert enrollment is not None


# ------------------------------------- B1: AI question approval -> question bank


def test_ai_question_approval_enters_question_bank(
    client: TestClient, auth: dict[str, str], workspace_url: str
) -> None:
    owner = _owner(client)
    course_url = f"{workspace_url}/courses/{ids.COURSE_FOUNDATIONS}"

    generated = client.post(
        f"{course_url}/ai/exams/generate",
        headers=owner,
        json={
            "material_id": None,
            "test_pattern": "mcq",
            "num_questions": 2,
            "total_marks": 4,
            "difficulty": "easy",
        },
    )
    assert generated.status_code == 201, generated.text
    request_id = generated.json()["request_id"]

    before = len(client.get(f"{course_url}/ai/questions/approved", headers=owner).json())

    approved = client.post(
        f"{workspace_url}/ai/exams/requests/{request_id}/approve",
        headers=owner,
        json={"approve": True},
    )
    assert approved.status_code == 200, approved.text

    bank = client.get(f"{course_url}/ai/questions/approved", headers=owner).json()
    assert len(bank) == before + 2

    # Learners cannot read the question bank.
    denied = client.get(f"{course_url}/ai/questions/approved", headers=auth)
    assert denied.status_code == 403


# ----------------------------------------------------- B2: AI lesson summaries


def test_ai_summary_draft_edit_publish(
    client: TestClient, auth: dict[str, str], workspace_url: str
) -> None:
    owner = _owner(client)
    course_url = f"{workspace_url}/courses/{ids.COURSE_FOUNDATIONS}"

    denied = client.post(f"{course_url}/ai/summaries/generate", headers=auth, json={})
    assert denied.status_code == 403

    created = client.post(
        f"{course_url}/ai/summaries/generate", headers=owner, json={"title": "Week 1 recap"}
    )
    assert created.status_code == 201, created.text
    summary = created.json()
    assert summary["status"] == "draft"
    assert summary["content"]
    summary_id = summary["id"]

    # Drafts are invisible to students.
    assert (
        client.get(f"{workspace_url}/ai/summaries/{summary_id}", headers=auth).status_code
        == 404
    )
    listed = client.get(f"{course_url}/ai/summaries", headers=auth)
    assert all(item["id"] != summary_id for item in listed.json()["items"])

    edited = client.put(
        f"{workspace_url}/ai/summaries/{summary_id}",
        headers=owner,
        json={"content": "Edited summary content"},
    )
    assert edited.status_code == 200
    assert edited.json()["content"] == "Edited summary content"

    published = client.post(
        f"{workspace_url}/ai/summaries/{summary_id}/publish", headers=owner
    )
    assert published.status_code == 200
    assert published.json()["status"] == "published"

    visible = client.get(f"{workspace_url}/ai/summaries/{summary_id}", headers=auth)
    assert visible.status_code == 200
    assert visible.json()["content"] == "Edited summary content"


# -------------------------------------------------------------- A4: TOTP MFA


def test_mfa_enrollment_login_replay_and_recovery(
    client: TestClient, auth: dict[str, str]
) -> None:
    setup = client.post("/api/v1/auth/mfa/setup", headers=auth)
    assert setup.status_code == 200, setup.text
    secret = setup.json()["secret"]
    assert setup.json()["otpauth_uri"].startswith("otpauth://totp/")
    assert "<svg" in setup.json()["qr_svg"]

    bad = client.post("/api/v1/auth/mfa/verify", headers=auth, json={"code": "000000"})
    assert bad.status_code == 401

    verified = client.post(
        "/api/v1/auth/mfa/verify", headers=auth, json={"code": generate_totp(secret)}
    )
    assert verified.status_code == 200, verified.text
    recovery_codes = verified.json()["recovery_codes"]
    assert len(recovery_codes) == 10

    status = client.get("/api/v1/auth/mfa/status", headers=auth)
    assert status.json()["enabled"] is True

    challenge = client.post("/api/v1/auth/mfa/challenge", headers=auth)
    token = challenge.json()["challenge_token"]

    login = client.post(
        "/api/v1/auth/mfa/validate",
        json={"challenge_token": token, "code": generate_totp(secret)},
    )
    assert login.status_code == 200, login.text
    assert login.json()["user"]["id"] == ids.USER_STUDENT

    # Replay of the same challenge is rejected.
    replay = client.post(
        "/api/v1/auth/mfa/validate",
        json={"challenge_token": token, "code": generate_totp(secret)},
    )
    assert replay.status_code == 404

    # Recovery codes are single use.
    token_two = client.post("/api/v1/auth/mfa/challenge", headers=auth).json()[
        "challenge_token"
    ]
    first_use = client.post(
        "/api/v1/auth/mfa/validate",
        json={"challenge_token": token_two, "recovery_code": recovery_codes[0]},
    )
    assert first_use.status_code == 200, first_use.text

    token_three = client.post("/api/v1/auth/mfa/challenge", headers=auth).json()[
        "challenge_token"
    ]
    second_use = client.post(
        "/api/v1/auth/mfa/validate",
        json={"challenge_token": token_three, "recovery_code": recovery_codes[0]},
    )
    assert second_use.status_code == 401


def test_mfa_rate_limits_failed_attempts(
    client: TestClient, auth: dict[str, str]
) -> None:
    setup = client.post("/api/v1/auth/mfa/setup", headers=auth).json()
    client.post(
        "/api/v1/auth/mfa/verify", headers=auth, json={"code": generate_totp(setup["secret"])}
    )
    for _ in range(5):
        token = client.post("/api/v1/auth/mfa/challenge", headers=auth).json()[
            "challenge_token"
        ]
        failed = client.post(
            "/api/v1/auth/mfa/validate",
            json={"challenge_token": token, "code": "000000"},
        )
        assert failed.status_code == 401
    token = client.post("/api/v1/auth/mfa/challenge", headers=auth).json()[
        "challenge_token"
    ]
    limited = client.post(
        "/api/v1/auth/mfa/validate", json={"challenge_token": token, "code": "000000"}
    )
    assert limited.status_code == 429


# ---------------------------------------- A2/A3: admin console and usage dashboard


def test_usage_dashboard_requires_staff(
    client: TestClient, auth: dict[str, str], workspace_url: str
) -> None:
    response = client.get(f"{workspace_url}/usage", headers=auth)
    assert response.status_code == 403


def test_usage_dashboard_reports_real_metrics(
    client: TestClient, workspace_url: str
) -> None:
    owner = _owner(client)
    response = client.get(f"{workspace_url}/usage", headers=owner)
    assert response.status_code == 200, response.text
    metrics = {item["metric_key"]: item for item in response.json()["metrics"]}
    # Alpha has 2 active students (Sam + Aisha), 2 courses and seeded enrollments.
    assert metrics["students.active"]["value"] == 2
    assert metrics["students.active"]["limit"] == 500
    assert metrics["courses.total"]["value"] == 2
    # Sam is enrolled in two courses; Beta enrollments are excluded by tenant scope.
    assert metrics["enrollments.total"]["value"] == 2

    # The daily snapshot is persisted for reporting (not enforcement).
    repository = client.app.state.container.repository
    snapshots = repository.list_usage_metrics(ids.WORKSPACE_ALPHA)
    assert snapshots
    assert {item.metric_key for item in snapshots} >= {"students.active", "courses.total"}


def test_admin_workspace_suspension_audit_and_reactivation(
    client: TestClient, workspace_url: str
) -> None:
    owner = _owner(client)

    suspended = client.put(
        f"/api/v1/admin/workspaces/{ids.WORKSPACE_BETA}/suspend", headers=owner
    )
    assert suspended.status_code == 200, suspended.text
    assert suspended.json()["status"] == "suspended"

    # Suspended workspace is no longer reachable (404, indistinguishable).
    beta = issue_session(client, ids.USER_BETA_STUDENT)
    denied = client.get(f"/api/v1/workspaces/{ids.WORKSPACE_BETA}/courses", headers=beta)
    assert denied.status_code == 404

    logs = client.get("/api/v1/admin/audit-logs", headers=owner)
    assert logs.status_code == 200
    assert any(item["action"] == "workspace.suspend" for item in logs.json()["items"])

    reactivated = client.put(
        f"/api/v1/admin/workspaces/{ids.WORKSPACE_BETA}/reactivate", headers=owner
    )
    assert reactivated.json()["status"] == "active"
    restored = client.get(f"/api/v1/workspaces/{ids.WORKSPACE_BETA}/courses", headers=beta)
    assert restored.status_code == 200


def test_admin_endpoints_require_platform_admin(
    client: TestClient, auth: dict[str, str]
) -> None:
    response = client.get("/api/v1/admin/workspaces", headers=auth)
    assert response.status_code == 403
