"""LLM provider backed by Groq when an API key is available, mock otherwise.

When ``GROQ_API_KEY`` is set in settings or the environment, real Groq chat
completions are used. When no key is configured, the provider falls back to
deterministic mock drafts so the demo keeps working offline.

Implements the ``LLMProvider`` protocol in ``app/ports/providers.py``.
"""

from __future__ import annotations

import json
import os
import re
from typing import Any

from app.kernel.settings import Settings
from app.ports.providers import LLMProvider


class GroqLLMProvider(LLMProvider):
    """LLM provider: real Groq completions when configured, mock drafts otherwise."""

    def __init__(self, settings: Settings | None = None) -> None:
        self.settings = settings or Settings()
        self._groq_client = None
        api_key = self.settings.groq_api_key or os.getenv("GROQ_API_KEY")
        if api_key:
            try:
                from groq import Groq

                self._groq_client = Groq(api_key=api_key)
            except ImportError:
                # groq SDK not installed; fall back to mock silently.
                self._groq_client = None

    # ------------------------------------------------------------------ #
    # LLMProvider protocol
    # ------------------------------------------------------------------ #

    def generate_structured(
        self, *, capability: str, prompt: str, schema: dict[str, Any]
    ) -> dict[str, Any]:
        if self._groq_client is not None:
            return self._groq_generate(capability, prompt, schema)
        return self._mock_generate(capability, prompt, schema)

    # ------------------------------------------------------------------ #
    # Real Groq path
    # ------------------------------------------------------------------ #

    def _groq_generate(
        self, capability: str, prompt: str, schema: dict[str, Any]
    ) -> dict[str, Any]:
        system = (
            "You are an AI assistant for Aula, a learning management system. "
            "Return ONLY valid JSON that exactly matches the provided JSON Schema. "
            "Do not wrap the response in markdown code fences. "
            f"Schema: {json.dumps(schema)}"
        )
        try:
            completion = self._groq_client.chat.completions.create(
                model=self.settings.groq_model,
                messages=[
                    {"role": "system", "content": system},
                    {"role": "user", "content": prompt},
                ],
                temperature=0.3,
                max_tokens=1500,
                response_format={"type": "json_object"},
            )
            content = completion.choices[0].message.content or "{}"
            return json.loads(content)
        except Exception:
            # Any Groq error falls back to mock so the demo never hard-fails.
            return self._mock_generate(capability, prompt, schema)

    # ------------------------------------------------------------------ #
    # Mock fallback (unchanged behavior)
    # ------------------------------------------------------------------ #

    def _mock_generate(
        self, capability: str, prompt: str, schema: dict[str, Any]
    ) -> dict[str, Any]:
        if capability == "ai.exam_generation":
            return self._mock_exam_generation(prompt)
        if capability == "ai.tutor":
            return self._mock_tutor(prompt)
        if capability == "ai.summary":
            return self._mock_summary(prompt)
        return {"reply": "Mock provider: capability not implemented."}

    def _mock_summary(self, prompt: str) -> dict[str, Any]:
        title = "Lesson summary"
        for line in prompt.splitlines():
            if line.startswith("Title:"):
                title = line[len("Title:"):].strip() or title
                break
        return {
            "summary": (
                f"{title}: This lesson introduces the core concepts and connects "
                "them to practical examples. Key points: start from the user's "
                "goal, make assumptions visible, and test with the smallest "
                "useful experiment. Review the lesson content and try the "
                "practice activity to reinforce your understanding."
            )
        }

    def _mock_exam_generation(self, prompt: str) -> dict[str, Any]:
        num_match = re.search(r"Number of questions:\s*(\d+)", prompt)
        difficulty_match = re.search(r"Difficulty level:\s*(\w+)", prompt)
        pattern_match = re.search(r"Test pattern:\s*(\w+)", prompt)
        marks_match = re.search(r"Total marks:\s*(\d+)", prompt)

        num_questions = int(num_match.group(1)) if num_match else 5
        difficulty = (difficulty_match.group(1) or "medium").lower()
        pattern = (pattern_match.group(1) or "mcq").lower()
        total_marks = int(marks_match.group(1)) if marks_match else num_questions * 2

        questions = []
        points_per_question = max(1, total_marks // num_questions)

        for i in range(1, num_questions + 1):
            if pattern == "mcq":
                questions.append({
                    "type": "mcq",
                    "body": {
                        "stem": f"[AI Draft {difficulty}] Sample MCQ question {i} based on the uploaded material?",
                        "options": [
                            {"id": "option_a", "text": "Option A"},
                            {"id": "option_b", "text": "Option B"},
                            {"id": "option_c", "text": "Option C"},
                            {"id": "option_d", "text": "Option D"},
                        ],
                    },
                    "answer_key": {"selected_option_id": "option_b"},
                    "grading_mode": "auto",
                    "default_points": points_per_question,
                    "position": i,
                })
            elif pattern == "true_false":
                questions.append({
                    "type": "true_false",
                    "body": {
                        "stem": f"[AI Draft {difficulty}] True or false: Sample statement {i} derived from the course material.",
                    },
                    "answer_key": {"value": i % 2 == 0},
                    "grading_mode": "auto",
                    "default_points": points_per_question,
                    "position": i,
                })
            elif pattern == "short_answer":
                questions.append({
                    "type": "short_answer",
                    "body": {
                        "stem": f"[AI Draft {difficulty}] Briefly explain concept {i} from the uploaded material.",
                    },
                    "answer_key": {"value": "Sample expected answer for short answer question."},
                    "grading_mode": "needs_review",
                    "default_points": points_per_question,
                    "position": i,
                })
            elif pattern == "long_answer":
                questions.append({
                    "type": "long_answer",
                    "body": {
                        "stem": f"[AI Draft {difficulty}] Discuss in detail topic {i} covered in the course material, with examples.",
                    },
                    "answer_key": {"value": "Sample expected long-form answer with rubric."},
                    "grading_mode": "needs_review",
                    "default_points": points_per_question * 2,
                    "position": i,
                })
            elif pattern == "multi_select":
                questions.append({
                    "type": "multi_select",
                    "body": {
                        "stem": f"[AI Draft {difficulty}] Select all correct statements about concept {i}.",
                        "options": [
                            {"id": "option_a", "text": "Statement A"},
                            {"id": "option_b", "text": "Statement B"},
                            {"id": "option_c", "text": "Statement C"},
                        ],
                    },
                    "answer_key": {"selected_option_ids": ["option_a", "option_c"]},
                    "grading_mode": "auto",
                    "default_points": points_per_question,
                    "position": i,
                })

        return {
            "title": f"AI-generated {pattern} exam ({difficulty})",
            "description": "This exam was generated by the AI assistant from your uploaded material. Review and approve before publishing.",
            "questions": questions,
        }

    def _mock_tutor(self, prompt: str) -> dict[str, Any]:
        lines = prompt.strip().split("\n")
        last_user = ""
        for line in reversed(lines):
            if line.startswith("user:"):
                last_user = line[len("user:"):].strip()
                break

        if not last_user:
            reply = "Hello! I'm your AI tutor. How can I help you with your course today?"
        elif any(word in last_user.lower() for word in ["exam", "quiz", "test"]):
            reply = (
                "I can help you prepare for exams! Based on your course material, "
                "I can explain key concepts, suggest practice questions, and review "
                "important topics. What would you like to focus on?"
            )
        elif any(word in last_user.lower() for word in ["hello", "hi", "hey"]):
            reply = (
                "Hello! I'm your AI tutor for this course. Ask me anything about the "
                "lessons, assignments, or course material, and I'll do my best to help."
            )
        else:
            reply = (
                f"That's a great question about: '{last_user}'. Based on the course "
                "material, here's what you should know: the key concepts are covered in "
                "your lessons. Would you like me to break this down further or suggest "
                "related topics to review?"
            )

        return {"reply": reply}


# Backwards-compatible name used elsewhere in the codebase.
MockLLMProvider = GroqLLMProvider
