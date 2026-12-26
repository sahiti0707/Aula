from __future__ import annotations

from datetime import UTC, datetime, timedelta

import pytest
from fastapi.testclient import TestClient

from app.kernel.settings import Settings
from app.main import create_app
from app.modules.demo import constants as ids


class FrozenClock:
    def __init__(self, current: datetime) -> None:
        self.current = current

    def now(self) -> datetime:
        return self.current

    def advance(self, **kwargs) -> None:
        self.current += timedelta(**kwargs)


@pytest.fixture
def clock() -> FrozenClock:
    return FrozenClock(datetime(2026, 12, 11, 9, 0, tzinfo=UTC))


@pytest.fixture
def app(clock: FrozenClock):
    return create_app(Settings(cors_origins=()), clock=clock)


@pytest.fixture
def client(app):
    with TestClient(app) as test_client:
        yield test_client


@pytest.fixture
def student_token(client: TestClient) -> str:
    response = client.post("/api/v1/demo/bootstrap")
    assert response.status_code == 200
    return response.json()["session"]["access_token"]


@pytest.fixture
def auth(student_token: str) -> dict[str, str]:
    return {"Authorization": f"Bearer {student_token}"}


@pytest.fixture
def workspace_url() -> str:
    return f"/api/v1/workspaces/{ids.WORKSPACE_ALPHA}"


def issue_session(client: TestClient, user_id: str) -> dict[str, str]:
    response = client.post("/api/v1/auth/demo-session", json={"user_id": user_id})
    assert response.status_code == 200, response.text
    return {"Authorization": f"Bearer {response.json()['access_token']}"}


def start_attempt(
    client: TestClient,
    workspace_url: str,
    auth: dict[str, str],
    key: str = "test-start-1",
):
    response = client.post(
        f"{workspace_url}/assessments/{ids.ASSESSMENT_QUIZ}/attempts",
        headers={**auth, "Idempotency-Key": key},
        json={"practice": False},
    )
    assert response.status_code == 201, response.text
    return response.json()
