"""Assessment summary lookup used by the assessment runner intro screen."""

from __future__ import annotations

from fastapi.testclient import TestClient

from app.modules.demo import constants as ids


def test_get_assessment_summary(
    client: TestClient, auth: dict[str, str], workspace_url: str
) -> None:
    response = client.get(f"{workspace_url}/assessments/{ids.ASSESSMENT_QUIZ}", headers=auth)
    assert response.status_code == 200, response.text
    body = response.json()
    assert body["id"] == ids.ASSESSMENT_QUIZ
    assert body["course_id"] == ids.COURSE_FOUNDATIONS
    assert body["title"]
    assert body["question_count"] >= 1
    assert body["duration_min"] is not None


def test_get_assessment_unknown_is_404(
    client: TestClient, auth: dict[str, str], workspace_url: str
) -> None:
    response = client.get(
        f"{workspace_url}/assessments/00000000-0000-4000-8000-00000000dead", headers=auth
    )
    assert response.status_code == 404
