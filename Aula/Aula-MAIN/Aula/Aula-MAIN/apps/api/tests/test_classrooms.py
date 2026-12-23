from __future__ import annotations

from datetime import UTC, datetime

import pytest
from fastapi.testclient import TestClient

from app.modules.demo import constants as ids
from app.modules.groups.models import GroupRecord
from tests.conftest import issue_session


def _owner(client: TestClient) -> dict[str, str]:
    return issue_session(client, ids.USER_OWNER)


def _create_classroom(client: TestClient, auth: dict[str, str], url: str, name: str) -> str:
    response = client.post(f"{url}/classrooms", headers=auth, json={"name": name})
    assert response.status_code == 201, response.text
    return response.json()["id"]


def test_staff_can_create_list_and_get_classroom(
    client: TestClient, workspace_url: str
) -> None:
    owner = _owner(client)

    listed = client.get(f"{workspace_url}/classrooms", headers=owner)
    assert listed.status_code == 200
    assert any(item["name"] == "Design Classroom" for item in listed.json()["items"])

    created = client.post(
        f"{workspace_url}/classrooms", headers=owner, json={"name": "Physics 201"}
    )
    assert created.status_code == 201, created.text
    body = created.json()
    assert body["name"] == "Physics 201"
    assert body["workspace_id"] == ids.WORKSPACE_ALPHA

    detail = client.get(f"{workspace_url}/classrooms/{body['id']}", headers=owner)
    assert detail.status_code == 200
    assert detail.json()["id"] == body["id"]


def test_student_cannot_create_or_manage_classrooms(
    client: TestClient, auth: dict[str, str], workspace_url: str
) -> None:
    denied = client.post(
        f"{workspace_url}/classrooms", headers=auth, json={"name": "Nope"}
    )
    assert denied.status_code == 403
    assert denied.json()["error"]["code"] == "permission_denied"


def test_student_sees_only_their_classrooms(
    client: TestClient, auth: dict[str, str], workspace_url: str
) -> None:
    response = client.get(f"{workspace_url}/classrooms/me", headers=auth)
    assert response.status_code == 200
    names = [item["name"] for item in response.json()["items"]]
    assert "Design Classroom" in names


def test_add_remove_member_and_duplicate_conflict(
    client: TestClient, workspace_url: str
) -> None:
    owner = _owner(client)
    classroom_id = _create_classroom(client, owner, workspace_url, "Roster Room")

    added = client.post(
        f"{workspace_url}/classrooms/{classroom_id}/members",
        headers=owner,
        json={"user_id": ids.USER_STUDENT},
    )
    assert added.status_code == 201, added.text
    assert added.json()["user_id"] == ids.USER_STUDENT

    duplicate = client.post(
        f"{workspace_url}/classrooms/{classroom_id}/members",
        headers=owner,
        json={"user_id": ids.USER_STUDENT},
    )
    assert duplicate.status_code == 409

    removed = client.delete(
        f"{workspace_url}/classrooms/{classroom_id}/members/{ids.USER_STUDENT}",
        headers=owner,
    )
    assert removed.status_code == 204

    members = client.get(
        f"{workspace_url}/classrooms/{classroom_id}/members", headers=owner
    )
    assert members.status_code == 200
    assert members.json()["items"] == []


def test_bulk_add_validates_and_paginates(
    client: TestClient, workspace_url: str
) -> None:
    owner = _owner(client)
    classroom_id = _create_classroom(client, owner, workspace_url, "Bulk Room")

    invalid = client.post(
        f"{workspace_url}/classrooms/{classroom_id}/members/bulk",
        headers=owner,
        json={"user_ids": []},
    )
    assert invalid.status_code == 422

    bulk = client.post(
        f"{workspace_url}/classrooms/{classroom_id}/members/bulk",
        headers=owner,
        json={
            "user_ids": [
                ids.USER_STUDENT,
                ids.USER_SECOND_STUDENT,
                ids.USER_FACULTY,
            ]
        },
    )
    assert bulk.status_code == 201, bulk.text
    assert bulk.json()["total"] == 3

    page = client.get(
        f"{workspace_url}/classrooms/{classroom_id}/members?limit=2&offset=0",
        headers=owner,
    )
    assert page.status_code == 200
    assert page.json()["total"] == 3
    assert len(page.json()["items"]) == 2

    page_two = client.get(
        f"{workspace_url}/classrooms/{classroom_id}/members?limit=2&offset=2",
        headers=owner,
    )
    assert len(page_two.json()["items"]) == 1


def test_member_search_is_server_side(
    client: TestClient, workspace_url: str
) -> None:
    owner = _owner(client)
    classroom_id = _create_classroom(client, owner, workspace_url, "Search Room")
    client.post(
        f"{workspace_url}/classrooms/{classroom_id}/members/bulk",
        headers=owner,
        json={"user_ids": [ids.USER_STUDENT, ids.USER_SECOND_STUDENT, ids.USER_FACULTY]},
    )

    all_members = client.get(
        f"{workspace_url}/classrooms/{classroom_id}/members?limit=2&offset=0",
        headers=owner,
    )
    assert all_members.json()["total"] == 3
    assert len(all_members.json()["items"]) == 2

    # Match a unique substring of the student id.
    needle = ids.USER_STUDENT[-4:]
    searched = client.get(
        f"{workspace_url}/classrooms/{classroom_id}/members?q={needle}",
        headers=owner,
    )
    assert searched.status_code == 200
    assert searched.json()["total"] == 1
    assert searched.json()["items"][0]["user_id"] == ids.USER_STUDENT

    # No matches.
    none = client.get(
        f"{workspace_url}/classrooms/{classroom_id}/members?q=zzzz-no-match",
        headers=owner,
    )
    assert none.json()["total"] == 0


def test_cross_workspace_classroom_access_is_404(
    client: TestClient, workspace_url: str
) -> None:
    owner = _owner(client)
    beta_url = f"/api/v1/workspaces/{ids.WORKSPACE_BETA}"
    response = client.get(f"{beta_url}/classrooms", headers=owner)
    assert response.status_code == 404
    assert response.json()["error"]["code"] == "not_found"


def test_classroom_membership_does_not_bypass_course_access(
    client: TestClient, workspace_url: str
) -> None:
    # Aisha has no course access grant for the foundations course.
    aisha = issue_session(client, ids.USER_SECOND_STUDENT)
    denied = client.get(f"{workspace_url}/courses/{ids.COURSE_FOUNDATIONS}", headers=aisha)
    assert denied.status_code == 403
    assert denied.json()["error"]["code"] == "course_access_denied"

    # Adding her to a classroom must not grant course content access.
    owner = _owner(client)
    classroom_id = _create_classroom(client, owner, workspace_url, "Access Check Room")
    added = client.post(
        f"{workspace_url}/classrooms/{classroom_id}/members",
        headers=owner,
        json={"user_id": ids.USER_SECOND_STUDENT},
    )
    assert added.status_code == 201

    still_denied = client.get(
        f"{workspace_url}/courses/{ids.COURSE_FOUNDATIONS}", headers=aisha
    )
    assert still_denied.status_code == 403


def test_inmemory_transaction_rolls_back_compound_write(client: TestClient) -> None:
    repository = client.app.state.container.repository
    before_classrooms = dict(repository.classrooms)
    before_memberships = dict(repository.classroom_memberships)

    now = datetime.now(UTC)
    with pytest.raises(RuntimeError):
        with repository.transaction():
            repository.create_classroom(
                GroupRecord("rollback-room", ids.WORKSPACE_ALPHA, "Rollback", "classroom", ids.USER_OWNER, now)
            )
            raise RuntimeError("boom")

    assert repository.classrooms == before_classrooms
    assert repository.classroom_memberships == before_memberships
