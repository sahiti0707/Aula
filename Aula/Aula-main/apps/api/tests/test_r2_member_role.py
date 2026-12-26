"""Member role update endpoint (People page backend)."""

from __future__ import annotations

from fastapi.testclient import TestClient

from app.modules.demo import constants as ids
from tests.conftest import issue_session


def test_owner_can_change_member_role(client: TestClient, workspace_url: str) -> None:
    owner = issue_session(client, ids.USER_OWNER)
    response = client.patch(
        f"{workspace_url}/members/{ids.USER_STUDENT}",
        headers=owner,
        json={"role": "faculty"},
    )
    assert response.status_code == 200, response.text
    assert response.json()["role"] == "faculty"

    members = client.get(f"{workspace_url}/members", headers=owner).json()["items"]
    updated = next(item for item in members if item["user_id"] == ids.USER_STUDENT)
    assert updated["role"] == "faculty"


def test_student_cannot_change_roles(
    client: TestClient, auth: dict[str, str], workspace_url: str
) -> None:
    response = client.patch(
        f"{workspace_url}/members/{ids.USER_SECOND_STUDENT}",
        headers=auth,
        json={"role": "faculty"},
    )
    assert response.status_code == 403


def test_invalid_role_is_rejected(client: TestClient, workspace_url: str) -> None:
    owner = issue_session(client, ids.USER_OWNER)
    response = client.patch(
        f"{workspace_url}/members/{ids.USER_STUDENT}",
        headers=owner,
        json={"role": "wizard"},
    )
    assert response.status_code == 422


def test_unknown_member_is_404(client: TestClient, workspace_url: str) -> None:
    owner = issue_session(client, ids.USER_OWNER)
    response = client.patch(
        f"{workspace_url}/members/00000000-0000-4000-8000-00000000dead",
        headers=owner,
        json={"role": "faculty"},
    )
    assert response.status_code == 404


def test_cross_workspace_member_update_is_404(
    client: TestClient, workspace_url: str
) -> None:
    beta = issue_session(client, ids.USER_BETA_STUDENT)
    response = client.patch(
        f"{workspace_url}/members/{ids.USER_STUDENT}",
        headers=beta,
        json={"role": "faculty"},
    )
    assert response.status_code == 404
