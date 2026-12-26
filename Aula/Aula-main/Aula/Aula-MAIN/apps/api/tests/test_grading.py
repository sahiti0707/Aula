import pytest
from fastapi.testclient import TestClient

from app.modules.assessments.grading import ObjectiveGrader
from app.modules.demo import constants as ids
from tests.conftest import start_attempt


@pytest.mark.parametrize(
    ("question_type", "answer", "key", "expected"),
    [
        ("mcq", {"selected_option_id": "a"}, {"selected_option_id": "a"}, 2.0),
        ("mcq", {"selected_option_id": "b"}, {"selected_option_id": "a"}, 0.0),
        (
            "multi_select",
            {"selected_option_ids": ["c", "a"]},
            {"selected_option_ids": ["a", "c"]},
            3.0,
        ),
        (
            "multi_select",
            {"selected_option_ids": ["a"]},
            {"selected_option_ids": ["a", "c"]},
            0.0,
        ),
        ("true_false", {"value": True}, {"value": True}, 1.0),
        ("true_false", {"value": False}, {"value": True}, 0.0),
    ],
)
def test_objective_grader(question_type, answer, key, expected) -> None:
    outcome = ObjectiveGrader().grade(
        {"type": question_type, "grading_mode": "auto", "answer_key": key},
        answer,
        expected if expected else 2.0,
    )
    assert outcome.score == expected
    assert outcome.status == "auto_graded"


def test_manual_answer_requires_review() -> None:
    outcome = ObjectiveGrader().grade(
        {"type": "short_answer", "grading_mode": "manual", "answer_key": {"text": "key"}},
        {"text": "A human should review this."},
        4,
    )
    assert outcome.score is None
    assert outcome.status == "needs_review"


def test_full_auto_grading_and_idempotent_submission(
    client: TestClient, auth: dict[str, str], workspace_url: str
) -> None:
    detail = start_attempt(client, workspace_url, auth, "grading-start-key")
    attempt_id = detail["attempt"]["id"]
    assert detail["attempt"]["deadline_at"] > detail["attempt"]["started_at"]
    assert "answer_key" not in str(detail)

    replay = client.post(
        f"{workspace_url}/assessments/{ids.ASSESSMENT_QUIZ}/attempts",
        headers={**auth, "Idempotency-Key": "grading-start-key"},
        json={"practice": False},
    )
    assert replay.status_code == 200
    assert replay.json()["attempt"]["id"] == attempt_id

    expected_answers = {
        "mcq": {"selected_option_id": "option_b"},
        "multi_select": {"selected_option_ids": ["option_c", "option_a"]},
        "true_false": {"value": True},
    }
    for question in detail["questions"]:
        response = client.put(
            f"{workspace_url}/attempts/{attempt_id}/answers/{question['id']}",
            headers=auth,
            json={"answer": expected_answers[question["type"]], "version": 1},
        )
        assert response.status_code == 200, response.text
        assert response.json()["version"] == 1

    submitted = client.post(f"{workspace_url}/attempts/{attempt_id}/submit", headers=auth)
    assert submitted.status_code == 200, submitted.text
    result = submitted.json()
    assert result["status"] == "graded"
    assert result["score"] == 6.0
    assert result["max_score"] == 6.0
    assert result["grading_status"] == "complete"
    assert result["released"] is True
    assert all(answer["is_correct"] for answer in result["answers"])

    repeated = client.post(f"{workspace_url}/attempts/{attempt_id}/submit", headers=auth)
    assert repeated.status_code == 200
    assert repeated.json() == result

    grades = client.get(f"{workspace_url}/me/grades", headers=auth).json()["items"]
    quiz_grade = next(item for item in grades if item["assessment_id"] == ids.ASSESSMENT_QUIZ)
    assert quiz_grade["score"] == 6.0
    assert quiz_grade["best_attempt_id"] == attempt_id
