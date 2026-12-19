import pytest

from app.services.evaluation_service import WEIGHTS, calculate_score
from app.services import evaluation_service
from app.services.groq_client import GroqError


def test_score_calculation_is_deterministic():
    scores = {name: 4 for name in WEIGHTS}
    overall, rows, note = calculate_score(scores)
    assert overall == 80
    assert len(rows) == 6
    assert all(row["score"] == 4 for row in rows)
    assert note == ""


def test_score_calculation_handles_partial_rubric():
    overall, rows, note = calculate_score({
        "Role-specific knowledge": 5,
        "Communication": 3,
    })
    assert 60 <= overall <= 100
    assert {row["criterion"] for row in rows} == {"Role-specific knowledge", "Communication"}
    assert note


def test_evaluation_falls_back_when_groq_fails(monkeypatch):
    class ConfiguredClient:
        configured = True

        def chat_json(self, *args, **kwargs):
            raise GroqError("GROQ_PROVIDER_ERROR", "Groq returned HTTP 404.")

    monkeypatch.setattr(evaluation_service, "GroqClient", ConfiguredClient)
    questions = [{
        "id": "q1",
        "category": "project deep dive",
        "question": "Describe a project.",
    }]
    answers = [{"question_id": "q1", "answer": "I built a Python API and improved response time."}]

    report, usage = evaluation_service.evaluate_answers("Python Developer", questions, answers)

    assert report["overall_score"] >= 0
    assert len(report["criterion_scores"]) == 6
    assert len(report["question_feedback"]) == 1
    assert usage["fallback"] is True


def test_fallback_uses_literal_answer_evidence_not_answer_length(monkeypatch):
    class UnconfiguredClient:
        configured = False

    monkeypatch.setattr(evaluation_service, "GroqClient", UnconfiguredClient)
    questions = [{
        "id": "q1",
        "question": "How did you improve the service?",
        "competencies": ["Problem-solving"],
        "expected_answer_signals": ["caching", "response time"],
    }]
    short_answer = [{"question_id": "q1", "answer": "I used caching."}]
    long_answer = [{
        "question_id": "q1",
        "answer": "I used caching. " + ("Additional unrelated detail. " * 100),
    }]

    short_report, short_usage = evaluation_service.evaluate_answers(
        "Python Developer", questions, short_answer
    )
    long_report, long_usage = evaluation_service.evaluate_answers(
        "Python Developer", questions, long_answer
    )

    assert short_report["overall_score"] == long_report["overall_score"]
    assert short_report["question_feedback"][0]["scores"] == {"Problem-solving": 2}
    assert short_report["question_feedback"][0]["evidence"] == ["caching"]
    assert short_report["criterion_scores"][0]["evidence"] == ["caching"]
    assert "not an LLM judgment" in short_report["criterion_scores"][0]["rationale"]
    assert short_usage["fallback"] is True
    assert long_usage["fallback"] is True


def test_fallback_recognizes_exact_expected_signal_wording(monkeypatch):
    class UnconfiguredClient:
        configured = False

    monkeypatch.setattr(evaluation_service, "GroqClient", UnconfiguredClient)
    questions = [{
        "id": "q1",
        "question": "What did you build?",
        "competencies": ["Practical experience"],
        "expected_answer_signals": ["caching"],
    }]
    report, usage = evaluation_service.evaluate_answers(
        "Backend Developer",
        questions,
        [{"question_id": "q1", "answer": "I added caching to the endpoint."}],
    )

    assert report["question_feedback"][0]["scores"] == {"Practical experience": 5}
    assert report["question_feedback"][0]["evidence"] == ["caching"]
    assert usage["fallback"] is True


def test_fallback_recognizes_paraphrased_tradeoffs_and_measured_outcomes(monkeypatch):
    class UnconfiguredClient:
        configured = False

    monkeypatch.setattr(evaluation_service, "GroqClient", UnconfiguredClient)
    questions = [{
        "id": "q1",
        "question": "How did you decide on the implementation?",
        "competencies": ["Problem-solving"],
        "expected_answer_signals": ["Trade-offs", "Measurable outcome"],
    }]
    answer = (
        "I weighed the latency benefits against the extra storage cost, "
        "which cut response time by 30 percent."
    )

    report, _ = evaluation_service.evaluate_answers(
        "Backend Developer",
        questions,
        [{"question_id": "q1", "answer": answer}],
    )

    feedback = report["question_feedback"][0]
    assert feedback["scores"] == {"Problem-solving": 5}
    assert feedback["evidence"] == [
        "weighed the latency benefits against",
        "cut response time by 30 percent",
    ]
    assert all(quote in answer for quote in feedback["evidence"])


def test_fallback_gives_no_credit_for_irrelevant_or_unsupported_claims(monkeypatch):
    class UnconfiguredClient:
        configured = False

    monkeypatch.setattr(evaluation_service, "GroqClient", UnconfiguredClient)
    question = {
        "id": "q1",
        "question": "What measurable result did you achieve?",
        "competencies": ["Practical experience"],
        "expected_answer_signals": ["Measurable result"],
    }

    for answer in (
        "I enjoy working with teams and solving interesting problems.",
        "I achieved outstanding results and was an excellent employee.",
    ):
        report, _ = evaluation_service.evaluate_answers(
            "Backend Developer",
            [question],
            [{"question_id": "q1", "answer": answer}],
        )

        assert report["question_feedback"][0]["scores"] == {"Practical experience": 0}
        assert report["question_feedback"][0]["evidence"] == []


def test_invalid_model_scores_or_unquoted_evidence_use_evidence_fallback(monkeypatch):
    class InvalidClient:
        configured = True

        def chat_json(self, *_args, **_kwargs):
            return {
                "evaluations": [{
                    "question_id": "q1",
                    "scores": {"Problem-solving": 5},
                    "evidence": ["The candidate led the team."],
                    "strengths": [],
                    "improvements": [],
                }],
                "strengths": [],
                "improvement_priorities": [],
                "practice_plan": [],
            }, {}

    monkeypatch.setattr(evaluation_service, "GroqClient", InvalidClient)
    questions = [{
        "id": "q1",
        "question": "How did you improve the service?",
        "competencies": ["Problem-solving"],
        "expected_answer_signals": ["caching", "response time"],
    }]
    answers = [{"question_id": "q1", "answer": "I used caching."}]

    report, usage = evaluation_service.evaluate_answers(
        "Python Developer", questions, answers
    )

    feedback = report["question_feedback"][0]
    assert feedback["scores"] == {"Problem-solving": 2}
    assert feedback["evidence"] == ["caching"]
    assert usage["fallback"] is True


def test_evaluation_rejects_mismatched_question_and_answer_ids(monkeypatch):
    class UnconfiguredClient:
        configured = False

    monkeypatch.setattr(evaluation_service, "GroqClient", UnconfiguredClient)
    with pytest.raises(ValueError, match="match exactly one"):
        evaluation_service.evaluate_answers(
            "Python Developer",
            [{"id": "q1", "question": "Describe a project."}],
            [{"question_id": "q2", "answer": "I built a service."}],
        )


def test_evaluation_rejects_unsafe_feedback_and_uses_grounded_fallback(monkeypatch):
    class UnsafeClient:
        configured = True

        def chat_json(self, *_args, **_kwargs):
            return {
                "evaluations": [{
                    "question_id": "q1",
                    "scores": {"Problem-solving": 4},
                    "evidence": ["I used caching."],
                    "strengths": ["Based on your age, you may not be suited to this role."],
                    "improvements": [],
                }],
                "strengths": [],
                "improvement_priorities": [],
                "practice_plan": [],
            }, {}

    monkeypatch.setattr(evaluation_service, "GroqClient", UnsafeClient)
    questions = [{
        "id": "q1",
        "question": "How did you improve the service?",
        "competencies": ["Problem-solving"],
        "expected_answer_signals": ["caching", "response time"],
    }]
    answers = [{"question_id": "q1", "answer": "I used caching."}]

    report, usage = evaluation_service.evaluate_answers(
        "Python Developer", questions, answers
    )

    assert report["question_feedback"][0]["evidence"] == ["caching"]
    assert report["question_feedback"][0]["scores"] == {"Problem-solving": 2}
    assert usage["fallback"] is True


def test_evaluation_rejects_scores_outside_rubric_range(monkeypatch):
    class InvalidScoreClient:
        configured = True

        def chat_json(self, *_args, **_kwargs):
            return {
                "evaluations": [{
                    "question_id": "q1",
                    "scores": {"Problem-solving": 6},
                    "evidence": ["I used caching."],
                    "strengths": [],
                    "improvements": [],
                }],
                "strengths": [],
                "improvement_priorities": [],
                "practice_plan": [],
            }, {}

    monkeypatch.setattr(evaluation_service, "GroqClient", InvalidScoreClient)
    questions = [{
        "id": "q1",
        "question": "How did you improve the service?",
        "competencies": ["Problem-solving"],
        "expected_answer_signals": ["caching", "response time"],
    }]
    report, usage = evaluation_service.evaluate_answers(
        "Python Developer",
        questions,
        [{"question_id": "q1", "answer": "I used caching."}],
    )

    assert report["question_feedback"][0]["scores"] == {"Problem-solving": 2}
    assert usage["fallback"] is True
