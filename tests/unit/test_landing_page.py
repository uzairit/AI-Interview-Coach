from pathlib import Path

import httpx
from streamlit.testing.v1 import AppTest


APP_PATH = Path(__file__).resolve().parents[2] / "streamlit_app.py"


def test_landing_page_cta_and_interview_modes(monkeypatch):
    app = AppTest.from_file(str(APP_PATH)).run()
    assert not app.exception
    page_text = "\n".join(element.value for element in app.markdown)
    assert "Practice for your" in page_text
    assert "sample-report" in page_text
    assert "Everything for a focused practice session" in page_text
    assert "landing_reports" == app.button(key="landing_reports").key

    app.button(key="hero_start").click().run()
    assert app.session_state["screen"] == "login"
    demo_button = next(button for button in app.button if button.label == "Try Demo without an account")
    demo_button.click().run()
    assert app.session_state["screen"] == "details"
    assert app.session_state["demo_mode"] is True
    assert any("Personalize your practice" in item.value for item in app.markdown)
    assert not app.exception

    monkeypatch.setattr(
        httpx.Client, "request",
        lambda *args, **kwargs: httpx.Response(
            200, json={"available": True, "missing_configuration": []}
        ),
    )
    app.session_state["screen"] = "setup"
    app.run()
    assert app.button(key="select_text").disabled
    app.button(key="select_video").click().run()
    assert app.session_state["mode_choice"] == "video"
    assert app.button(key="select_video").disabled
    assert not app.exception


def test_report_dashboard_renders():
    app = AppTest.from_file(str(APP_PATH)).run()
    app.session_state["screen"] = "results"
    app.session_state["auth_user"] = {"id": "test", "name": "Test", "email": "test@example.com"}
    app.session_state["report"] = {
        "completion_status": "complete",
        "overall_score": 82,
        "performance_label": "Strong",
        "criterion_scores": [{"criterion": "Communication", "score": 4, "percentage": 80}],
        "strengths": ["Clear examples"],
        "improvement_priorities": ["Add detail"],
        "practice_plan": ["Practice a concise example"],
        "question_feedback": [],
        "disclaimer": "Practice guidance only.",
    }
    app.run()
    assert not app.exception
    content = "\n".join(item.value for item in app.markdown)
    assert "Score breakdown" in content
    assert "Communication" in content
    assert "Practice plan" in content


def test_text_practice_focuses_on_current_question(monkeypatch):
    app = AppTest.from_file(str(APP_PATH)).run()
    app.session_state["screen"] = "interview"
    app.session_state["auth_user"] = {"id": "test", "name": "Test", "email": "test@example.com"}
    app.session_state["interview_id"] = "test-interview"
    app.session_state["candidate"] = {"target_role": "Software engineer"}
    monkeypatch.setattr(
        httpx.Client, "request",
        lambda *args, **kwargs: httpx.Response(200, json={
            "status": "in_progress", "mode": "text", "question_count": 6,
            "current_question_index": 0, "current_question": "Describe a project.",
            "messages": [{"speaker": "assistant", "content": "Describe a project."}],
        }),
    )
    app.run()
    assert not app.exception
    assert any("Current question" in item.value for item in app.markdown)
    assert any("Question 1 of 6" in item.value for item in app.markdown)


def test_video_practice_keeps_only_player_and_feedback_action(monkeypatch):
    app = AppTest.from_file(str(APP_PATH)).run()
    app.session_state["screen"] = "interview"
    app.session_state["auth_user"] = {"id": "test", "name": "Test", "email": "test@example.com"}
    app.session_state["interview_id"] = "test-video"
    app.session_state["video_session"] = {"embed_url": "https://example.com/room"}
    monkeypatch.setattr(
        httpx.Client, "request",
        lambda *args, **kwargs: httpx.Response(200, json={
            "mode": "video", "current_question": "A sample question",
            "question_count": 6, "current_question_index": 0,
        }),
    )
    app.run()
    assert not app.exception
    assert not app.toggle
    assert not app.info
    assert any(button.label == "Get feedback" for button in app.button)
    assert any(button.label == "Exit full screen" for button in app.button)
    assert not any("A sample question" in item.value for item in app.markdown)
