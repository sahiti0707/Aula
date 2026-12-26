from fastapi.testclient import TestClient

from tests.conftest import start_attempt


def test_stale_and_skipped_answer_versions_do_not_overwrite(
    client: TestClient, auth: dict[str, str], workspace_url: str
) -> None:
    detail = start_attempt(client, workspace_url, auth, "version-start")
    attempt_id = detail["attempt"]["id"]
    question_id = detail["questions"][0]["id"]
    url = f"{workspace_url}/attempts/{attempt_id}/answers/{question_id}"

    first = client.put(
        url,
        headers=auth,
        json={"answer": {"selected_option_id": "option_a"}, "version": 1},
    )
    assert first.status_code == 200

    stale = client.put(
        url,
        headers=auth,
        json={"answer": {"selected_option_id": "option_b"}, "version": 1},
    )
    assert stale.status_code == 409
    assert stale.json()["error"]["code"] == "stale_version"
    assert stale.json()["error"]["details"]["expected_version"] == 2

    skipped = client.put(
        url,
        headers=auth,
        json={"answer": {"selected_option_id": "option_b"}, "version": 3},
    )
    assert skipped.status_code == 409
    assert skipped.json()["error"]["details"]["current_version"] == 1

    saved = client.get(f"{workspace_url}/attempts/{attempt_id}", headers=auth).json()
    answer = next(item for item in saved["questions"] if item["id"] == question_id)["answer"]
    assert answer["version"] == 1
    assert answer["answer"] == {"selected_option_id": "option_a"}

    second = client.put(
        url,
        headers=auth,
        json={"answer": {"selected_option_id": "option_b"}, "version": 2},
    )
    assert second.status_code == 200
    assert second.json()["version"] == 2
