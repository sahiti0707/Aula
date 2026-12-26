from __future__ import annotations

from fastapi.testclient import TestClient

from app.modules.courses.models import CourseRecord
from app.modules.demo import constants as ids
from tests.conftest import issue_session


def test_create_cloned_course_is_stored_and_retrievable(client: TestClient) -> None:
    """A cloned course is persisted in the normal course store and readable back.

    Regression guard for create_cloned_course storing into an uninitialized
    attribute instead of self.courses.
    """
    repository = client.app.state.container.repository
    original = repository.get_course(ids.WORKSPACE_ALPHA, ids.COURSE_FOUNDATIONS)
    assert original is not None

    cloned = CourseRecord(
        id="00000000-0000-4000-8000-00000000c101",
        workspace_id=original.workspace_id,
        title=original.title + " (clone)",
        slug=original.slug + "-clone",
        summary=original.summary,
        status=original.status,
        visibility=original.visibility,
        owner_user_id=original.owner_user_id,
        start_at=original.start_at,
        end_at=original.end_at,
    )

    repository.create_cloned_course(cloned)

    assert repository.get_course(ids.WORKSPACE_ALPHA, cloned.id) == cloned
    assert cloned.id in {item.id for item in repository.list_courses(ids.WORKSPACE_ALPHA)}


def test_clone_course_endpoint_returns_full_summary_and_is_retrievable(
    client: TestClient, workspace_url: str
) -> None:
    owner = issue_session(client, ids.USER_OWNER)
    original = client.get(
        f"{workspace_url}/courses/{ids.COURSE_FOUNDATIONS}", headers=owner
    ).json()

    response = client.post(
        f"{workspace_url}/courses/{ids.COURSE_FOUNDATIONS}/clone", headers=owner
    )
    assert response.status_code == 200, response.text
    body = response.json()

    # A new course id, with the full CourseSummary contract populated.
    assert body["id"] != ids.COURSE_FOUNDATIONS
    assert body["title"] == original["title"]
    for field in ("summary", "visibility", "owner_user_id", "module_count", "lesson_count"):
        assert field in body
    assert body["module_count"] == original["module_count"]
    assert body["lesson_count"] == original["lesson_count"]

    # The clone is retrievable through the normal API.
    fetched = client.get(f"{workspace_url}/courses/{body['id']}", headers=owner)
    assert fetched.status_code == 200, fetched.text
    assert fetched.json()["id"] == body["id"]


def test_clone_copies_modules_and_lessons_with_new_ids(
    client: TestClient, workspace_url: str
) -> None:
    owner = issue_session(client, ids.USER_OWNER)
    original = client.get(
        f"{workspace_url}/courses/{ids.COURSE_FOUNDATIONS}", headers=owner
    ).json()
    clone = client.post(
        f"{workspace_url}/courses/{ids.COURSE_FOUNDATIONS}/clone", headers=owner
    ).json()
    detail = client.get(f"{workspace_url}/courses/{clone['id']}", headers=owner).json()

    assert len(detail["modules"]) == len(original["modules"])
    original_module_ids = {module["id"] for module in original["modules"]}
    cloned_module_ids = {module["id"] for module in detail["modules"]}
    assert cloned_module_ids.isdisjoint(original_module_ids)

    original_lesson_ids = {
        lesson["id"] for module in original["modules"] for lesson in module["lessons"]
    }
    cloned_lessons = [lesson for module in detail["modules"] for lesson in module["lessons"]]
    assert len(cloned_lessons) == len(original_lesson_ids)
    assert {lesson["id"] for lesson in cloned_lessons}.isdisjoint(original_lesson_ids)

    # Lessons hang off the cloned modules, never the originals.
    for module in detail["modules"]:
        assert all(lesson["module_id"] == module["id"] for lesson in module["lessons"])


def test_clone_course_requires_owner_or_staff(
    client: TestClient, auth: dict[str, str], workspace_url: str
) -> None:
    response = client.post(
        f"{workspace_url}/courses/{ids.COURSE_FOUNDATIONS}/clone", headers=auth
    )
    assert response.status_code == 403
    assert response.json()["error"]["code"] == "permission_denied"


def test_clone_course_unknown_source_returns_404(
    client: TestClient, workspace_url: str
) -> None:
    owner = issue_session(client, ids.USER_OWNER)
    response = client.post(
        f"{workspace_url}/courses/00000000-0000-4000-8000-00000000dead/clone",
        headers=owner,
    )
    assert response.status_code == 404
    assert response.json()["error"]["code"] == "not_found"


def test_clone_course_cannot_cross_workspace(
    client: TestClient, workspace_url: str
) -> None:
    owner = issue_session(client, ids.USER_OWNER)
    # COURSE_BETA belongs to WORKSPACE_BETA; cloning it via the Alpha path must 404.
    response = client.post(
        f"{workspace_url}/courses/{ids.COURSE_BETA}/clone", headers=owner
    )
    assert response.status_code == 404
    assert response.json()["error"]["code"] == "not_found"


def _foundations_slug(client: TestClient, owner: dict[str, str], workspace_url: str) -> str:
    detail = client.get(f"{workspace_url}/courses/{ids.COURSE_FOUNDATIONS}", headers=owner)
    assert detail.status_code == 200, detail.text
    return detail.json()["slug"]


def _preinsert_course(
    client: TestClient, course_id: str, workspace_id: str, slug: str
) -> None:
    repository = client.app.state.container.repository
    repository.create_cloned_course(
        CourseRecord(
            id=course_id,
            workspace_id=workspace_id,
            title="Pre-existing",
            slug=slug,
            summary="",
            status="published",
            visibility="assigned",
            owner_user_id=ids.USER_OWNER,
            start_at=None,
            end_at=None,
        )
    )


def test_first_clone_gets_unique_slug(
    client: TestClient, workspace_url: str
) -> None:
    owner = issue_session(client, ids.USER_OWNER)
    base = _foundations_slug(client, owner, workspace_url)

    response = client.post(
        f"{workspace_url}/courses/{ids.COURSE_FOUNDATIONS}/clone", headers=owner
    )
    assert response.status_code == 200, response.text
    assert response.json()["slug"] == f"{base}-copy"


def test_repeated_clones_receive_distinct_slugs(
    client: TestClient, workspace_url: str
) -> None:
    owner = issue_session(client, ids.USER_OWNER)
    base = _foundations_slug(client, owner, workspace_url)

    slugs = []
    for _ in range(3):
        response = client.post(
            f"{workspace_url}/courses/{ids.COURSE_FOUNDATIONS}/clone", headers=owner
        )
        assert response.status_code == 200, response.text
        slugs.append(response.json()["slug"])

    assert slugs == [f"{base}-copy", f"{base}-copy-2", f"{base}-copy-3"]
    assert len(set(slugs)) == 3


def test_existing_candidate_slugs_are_skipped(
    client: TestClient, workspace_url: str
) -> None:
    owner = issue_session(client, ids.USER_OWNER)
    base = _foundations_slug(client, owner, workspace_url)
    _preinsert_course(client, "pre-copy", ids.WORKSPACE_ALPHA, f"{base}-copy")
    _preinsert_course(client, "pre-copy-2", ids.WORKSPACE_ALPHA, f"{base}-copy-2")

    response = client.post(
        f"{workspace_url}/courses/{ids.COURSE_FOUNDATIONS}/clone", headers=owner
    )
    assert response.status_code == 200, response.text
    assert response.json()["slug"] == f"{base}-copy-3"


def test_slug_uniqueness_is_workspace_scoped(
    client: TestClient, workspace_url: str
) -> None:
    owner = issue_session(client, ids.USER_OWNER)
    base = _foundations_slug(client, owner, workspace_url)
    # Same candidate slug, but in the other workspace: must not block Alpha.
    _preinsert_course(client, "beta-copy", ids.WORKSPACE_BETA, f"{base}-copy")

    response = client.post(
        f"{workspace_url}/courses/{ids.COURSE_FOUNDATIONS}/clone", headers=owner
    )
    assert response.status_code == 200, response.text
    assert response.json()["slug"] == f"{base}-copy"
