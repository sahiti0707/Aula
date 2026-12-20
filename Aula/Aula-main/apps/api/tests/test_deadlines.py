from datetime import UTC, datetime

from fastapi.testclient import TestClient

from app.modules.assessments import compute_deadline
from tests.conftest import FrozenClock, start_attempt


def test_duration_deadline_is_capped_by_assessment_close() -> None:
    started = datetime(2026, 12, 11, 9, 0, tzinfo=UTC)
    close = datetime(2026, 12, 11, 9, 15, tzinfo=UTC)
    assert compute_deadline(started, 30, close) == close
    assert compute_deadline(started, 30, None) == datetime(2026, 12, 11, 9, 30, tzinfo=UTC)
    assert compute_deadline(started, None, close) == close


def test_exact_server_deadline_auto_submits_and_rejects_late_save(
    client: TestClient,
    auth: dict[str, str],
    workspace_url: str,
    clock: FrozenClock,
) -> None:
    detail = start_attempt(client, workspace_url, auth, "deadline-start")
    attempt_id = detail["attempt"]["id"]
    question_id = detail["questions"][0]["id"]
    deadline = detail["attempt"]["deadline_at"]

    clock.advance(minutes=30)
    late = client.put(
        f"{workspace_url}/attempts/{attempt_id}/answers/{question_id}",
        headers=auth,
        json={"answer": {"selected_option_id": "option_b"}, "version": 1},
    )
    assert late.status_code == 410
    assert late.json()["error"]["code"] == "attempt_closed"

    resumed = client.get(f"{workspace_url}/attempts/{attempt_id}", headers=auth)
    assert resumed.status_code == 200
    assert resumed.json()["attempt"]["status"] == "auto_submitted"
    assert resumed.json()["attempt"]["submitted_at"] == deadline
    assert resumed.json()["questions"][0]["answer"]["version"] == 0

    first_submit = client.post(f"{workspace_url}/attempts/{attempt_id}/submit", headers=auth)
    second_submit = client.post(f"{workspace_url}/attempts/{attempt_id}/submit", headers=auth)
    assert first_submit.status_code == second_submit.status_code == 200
    assert first_submit.json() == second_submit.json()
    assert first_submit.json()["status"] == "auto_submitted"
    assert first_submit.json()["score"] == 0.0
