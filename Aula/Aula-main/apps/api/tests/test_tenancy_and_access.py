from fastapi.testclient import TestClient

from app.modules.demo import constants as ids
from tests.conftest import issue_session, start_attempt


def test_cross_tenant_workspace_and_resources_return_404(
    client: TestClient, auth: dict[str, str], workspace_url: str
) -> None:
    beta_auth = issue_session(client, ids.USER_BETA_STUDENT)
    beta_url = f"/api/v1/workspaces/{ids.WORKSPACE_BETA}"

    wrong_workspace = client.get(f"{workspace_url}/courses", headers=beta_auth)
    assert wrong_workspace.status_code == 404
    assert wrong_workspace.json()["error"]["code"] == "not_found"

    reverse = client.get(f"{beta_url}/courses", headers=auth)
    assert reverse.status_code == 404

    beta_lesson_via_alpha = client.get(
        f"{workspace_url}/lessons/{ids.LESSON_BETA}/view", headers=auth
    )
    assert beta_lesson_via_alpha.status_code == 404

    beta_assessment_via_alpha = client.get(
        f"{workspace_url}/assessments/{ids.ASSESSMENT_BETA}/status", headers=auth
    )
    assert beta_assessment_via_alpha.status_code == 404

    detail = start_attempt(client, workspace_url, auth, "tenant-attempt")
    beta_attempt_read = client.get(
        f"{beta_url}/attempts/{detail['attempt']['id']}", headers=beta_auth
    )
    assert beta_attempt_read.status_code == 404


def test_membership_is_not_course_access(client: TestClient, workspace_url: str) -> None:
    no_grant_auth = issue_session(client, ids.USER_SECOND_STUDENT)
    listed = client.get(f"{workspace_url}/courses", headers=no_grant_auth)
    assert listed.status_code == 200
    assert listed.json()["items"] == []

    denied = client.get(f"{workspace_url}/courses/{ids.COURSE_FOUNDATIONS}", headers=no_grant_auth)
    assert denied.status_code == 403
    assert denied.json()["error"]["code"] == "course_access_denied"


def test_invite_is_staff_only_and_delivery_is_explicitly_stubbed(
    client: TestClient, auth: dict[str, str], workspace_url: str
) -> None:
    forbidden = client.post(
        f"{workspace_url}/invitations",
        headers=auth,
        json={"emails": ["new@demo.test"], "role": "student"},
    )
    assert forbidden.status_code == 403

    owner_auth = issue_session(client, ids.USER_OWNER)
    response = client.post(
        f"{workspace_url}/invitations",
        headers=owner_auth,
        json={
            "emails": ["faculty@demo.test", "new@demo.test", "new@demo.test"],
            "role": "student",
        },
    )
    assert response.status_code == 201, response.text
    body = response.json()
    assert [item["email"] for item in body["created"]] == ["new@demo.test"]
    assert body["created"][0]["delivery_status"] == "stubbed_no_email_sent"
    assert {item["reason"] for item in body["skipped"]} == {
        "already_a_member",
        "duplicate_in_request",
    }
    assert body["delivery"] == "stubbed_no_email_sent"
