"""AI tutor session/message flow (wiring regression: router must use ai_tutor)."""

from __future__ import annotations

from fastapi.testclient import TestClient

from app.modules.demo import constants as ids


def test_tutor_session_and_messages(
    client: TestClient, auth: dict[str, str], workspace_url: str
) -> None:
    course = ids.COURSE_DATA

    listed = client.get(f"{workspace_url}/courses/{course}/ai/tutor/sessions", headers=auth)
    assert listed.status_code == 200, listed.text

    created = client.post(
        f"{workspace_url}/courses/{course}/ai/tutor/sessions",
        headers=auth,
        json={"title": "Test tutoring"},
    )
    assert created.status_code == 201, created.text
    session_id = created.json()["id"]

    sent = client.post(
        f"{workspace_url}/ai/tutor/sessions/{session_id}/messages",
        headers=auth,
        json={"course_id": course, "message": "Explain variables"},
    )
    assert sent.status_code == 200, sent.text
    assert [item["role"] for item in sent.json()] == ["user", "assistant"]

    messages = client.get(
        f"{workspace_url}/ai/tutor/sessions/{session_id}/messages", headers=auth
    )
    assert messages.status_code == 200, messages.text
    assert len(messages.json()) == 2
