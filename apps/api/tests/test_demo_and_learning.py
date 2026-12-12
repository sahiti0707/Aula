from fastapi.testclient import TestClient

from app.modules.demo import constants as ids


def test_health_and_bootstrap_are_coherent_and_hide_keys(
    client: TestClient, auth: dict[str, str], workspace_url: str
) -> None:
    health = client.get("/health")
    assert health.status_code == 200
    assert health.json()["persistence"] == "in_memory_process_local"

    response = client.post("/api/v1/demo/bootstrap")
    assert response.status_code == 200
    state = response.json()
    assert state["workspace"]["id"] == ids.WORKSPACE_ALPHA
    assert state["user"]["id"] == ids.USER_STUDENT
    assert len(state["courses"]) == 2
    assert len(state["assessments"]) == 2
    assert len(state["members"]) == 4
    assert len(state["grades"]) == 1
    assert len(state["schedule"]) == 2
    assert state["courses"][0]["modules"][0]["lessons"]
    assert state["session"]["token_type"] == "bearer"
    assert "answer_key" not in response.text
    assert state["schedule"][0]["join_url"] is not None
    assert state["schedule"][1]["join_url"] is None

    me = client.get("/api/v1/me", headers=auth)
    assert me.status_code == 200
    assert me.json()["user"]["id"] == ids.USER_STUDENT


def test_lesson_progress_outline_and_reset(
    client: TestClient, auth: dict[str, str], workspace_url: str
) -> None:
    saved = client.put(
        f"{workspace_url}/lessons/{ids.LESSON_ARCHITECTURE}/progress",
        headers=auth,
        json={"status": "completed"},
    )
    assert saved.status_code == 200
    assert saved.json()["status"] == "completed"
    assert saved.json()["course_progress_percent"] == 66.7

    outline = client.get(f"{workspace_url}/courses/{ids.COURSE_FOUNDATIONS}/outline", headers=auth)
    lessons = [lesson for module in outline.json()["modules"] for lesson in module["lessons"]]
    architecture = next(item for item in lessons if item["id"] == ids.LESSON_ARCHITECTURE)
    assert architecture["progress_status"] == "completed"

    reset = client.post("/api/v1/demo/reset")
    assert reset.status_code == 200
    fresh_auth = {"Authorization": f"Bearer {reset.json()['session']['access_token']}"}
    restored = client.get(
        f"{workspace_url}/courses/{ids.COURSE_FOUNDATIONS}/outline", headers=fresh_auth
    )
    lessons = [lesson for module in restored.json()["modules"] for lesson in module["lessons"]]
    architecture = next(item for item in lessons if item["id"] == ids.LESSON_ARCHITECTURE)
    assert architecture["progress_status"] == "in_progress"
