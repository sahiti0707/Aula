from __future__ import annotations

from dataclasses import dataclass
from typing import Any

from app.modules.assessments.schemas import QuestionTypePublic


@dataclass(frozen=True, slots=True)
class GradeOutcome:
    score: float | None
    status: str
    is_correct: bool | None


class QuestionTypeRegistry:
    _types = {
        "mcq": ("auto", "Single option id"),
        "multi_select": ("auto", "Set of option ids; exact match"),
        "true_false": ("auto", "Boolean"),
        "short_answer": ("manual", "Plain text"),
        "long_answer": ("manual", "Plain text"),
        "coding": ("manual", "Source text; never executed by this API"),
        "file_upload": ("manual", "File id payload"),
    }

    @classmethod
    def list(cls) -> list[QuestionTypePublic]:
        return [
            QuestionTypePublic(
                type=question_type,
                grading_mode=grading_mode,
                config_schema={
                    "type": "object",
                    "description": description,
                    "properties": {"answer": {}},
                },
            )
            for question_type, (grading_mode, description) in cls._types.items()
        ]

    @classmethod
    def grading_mode(cls, question_type: str) -> str:
        return cls._types.get(question_type, ("manual", ""))[0]


class ObjectiveGrader:
    """Pure snapshot grader. It never reads the current question-bank row."""

    def grade(self, snapshot: dict[str, Any], answer: Any, points: float) -> GradeOutcome:
        question_type = snapshot["type"]
        mode = snapshot.get("grading_mode") or QuestionTypeRegistry.grading_mode(question_type)
        if answer is None:
            return GradeOutcome(0.0, "auto_graded", False)
        if mode == "manual":
            return GradeOutcome(None, "needs_review", None)

        key = snapshot.get("answer_key")
        if question_type == "mcq":
            selected = self._value(answer, "selected_option_id", "option_id", "value")
            correct = selected == self._value(key, "selected_option_id", "option_id", "value")
        elif question_type == "multi_select":
            selected = self._values(answer, "selected_option_ids", "option_ids", "values")
            expected = self._values(key, "selected_option_ids", "option_ids", "values")
            correct = (
                selected is not None and expected is not None and set(selected) == set(expected)
            )
        elif question_type == "true_false":
            selected = self._value(answer, "value", "answer")
            expected = self._value(key, "value", "answer")
            correct = isinstance(selected, bool) and selected is expected
        else:
            return GradeOutcome(None, "needs_review", None)
        return GradeOutcome(points if correct else 0.0, "auto_graded", correct)

    @staticmethod
    def _value(value: Any, *keys: str) -> Any:
        if isinstance(value, dict):
            for key in keys:
                if key in value:
                    return value[key]
            return None
        return value

    @staticmethod
    def _values(value: Any, *keys: str) -> list[Any] | None:
        selected = ObjectiveGrader._value(value, *keys)
        return selected if isinstance(selected, list) else None
