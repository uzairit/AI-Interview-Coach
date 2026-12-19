import os
from typing import Any
from urllib.parse import urlsplit

import httpx
import streamlit as st
import streamlit.components.v1 as components
from html import escape

from coach_ui import (bar, brand, feedback_list, full_screen_loader, heading, html, icon,
                      install_styles, score_ring, session_progress)
from coach_landing import render_app_nav, render_home, render_workflow_progress


API_BASE_URL = os.getenv("API_BASE_URL", "http://127.0.0.1:8000").rstrip("/")
MAX_RESUME_SIZE = 5 * 1024 * 1024

st.set_page_config(
    page_title="AI Interview Coach",
    page_icon="🎙️",
    layout="wide",
)

install_styles()


class ApiError(RuntimeError):
    def __init__(self, message: str, status_code: int | None = None):
        super().__init__(message)
        self.status_code = status_code


def api_client() -> httpx.Client:
    if "api_client" not in st.session_state:
        client = httpx.Client(
            base_url=API_BASE_URL,
            timeout=httpx.Timeout(60.0),
        )
        browser_token = st.context.cookies.get("interview_session")
        api_host = urlsplit(API_BASE_URL).hostname
        if browser_token and api_host:
            client.cookies.set("interview_session", browser_token, domain=api_host, path="/")
        st.session_state.api_client = client
    return st.session_state.api_client


def api_request(method: str, path: str, **kwargs: Any) -> dict[str, Any]:
    headers = dict(kwargs.pop("headers", {}))
    auth_token = st.session_state.get("auth_token")
    if auth_token:
        headers["Authorization"] = f"Bearer {auth_token}"
    if headers:
        kwargs["headers"] = headers

    try:
        response = api_client().request(method, path, **kwargs)
    except httpx.TimeoutException as exc:
        raise ApiError("The API request timed out. Please try again.") from exc
    except httpx.RequestError as exc:
        raise ApiError(f"Could not connect to the API at {API_BASE_URL}. Start the FastAPI server and retry.") from exc

    try:
        data = response.json()
    except ValueError as exc:
        raise ApiError(f"The API returned an unreadable response (HTTP {response.status_code}).") from exc

    if not response.is_success:
        error = data.get("error", {})
        detail = data.get("detail", {})
        message = error.get("message") if isinstance(error, dict) else None
        if not message and isinstance(detail, dict):
            message = detail.get("message")
        if not message and isinstance(detail, str):
            message = detail
        raise ApiError(message or f"Request failed with HTTP {response.status_code}.", response.status_code)
    return data


def set_screen(screen: str) -> None:
    st.session_state.screen = screen


def reset_practice_state() -> None:
    for key, value in {
        "candidate": None, "resume_id": None, "profile": None,
        "interview_id": None, "report": None, "video_session": None,
        "video_ending": False, "video_transcript": [],
        "video_provider_status": "connecting", "video_error": None,
        "mode_choice": "text",
    }.items():
        st.session_state[key] = value


def clear_api_cookies() -> None:
    client = st.session_state.get("api_client")
    if client:
        client.cookies.clear()


def start_practicing() -> None:
    if not st.session_state.get("auth_user") and not st.session_state.get("demo_mode"):
        set_screen("login")
        return
    reset_practice_state()
    set_screen("details")


def start_demo() -> None:
    clear_api_cookies()
    st.session_state.auth_token = None
    st.session_state.auth_user = None
    st.session_state.demo_mode = True
    st.session_state.demo_name = "Coder"
    st.session_state.demo_role = "Software Engineer"
    reset_practice_state()
    set_screen("details")


def complete_sign_in(result: dict[str, Any]) -> None:
    clear_api_cookies()
    st.session_state.auth_token = result["token"]
    st.session_state.auth_user = result["account"]
    st.session_state.demo_mode = False
    st.session_state.auth_error = None
    reset_practice_state()
    set_screen("details")


def sign_out() -> None:
    try:
        api_request("POST", "/api/v1/auth/logout")
    except ApiError as exc:
        st.session_state.auth_error = str(exc)
        return
    st.session_state.auth_token = None
    st.session_state.auth_user = None
    st.session_state.auth_error = None
    st.session_state.demo_mode = False
    clear_api_cookies()
    reset_practice_state()
    set_screen("home")


def choose_mode(mode: str) -> None:
    st.session_state.mode_choice = mode


def toggle_video_room() -> None:
    st.session_state.video_room_expanded = not st.session_state.get("video_room_expanded", True)


def initialize_state() -> None:
    defaults = {
        "screen": "home",
        "candidate": None,
        "resume_id": None,
        "profile": None,
        "interview_id": None,
        "report": None,
        "video_session": None,
        "video_ending": False,
        "video_transcript": [],
        "video_provider_status": "connecting",
        "video_error": None,
        "auth_token": None,
        "auth_user": None,
        "auth_error": None,
        "demo_mode": False,
        "demo_name": "",
        "demo_role": "",
    }
    for key, value in defaults.items():
        if key not in st.session_state:
            st.session_state[key] = value


def render_candidate_details() -> None:
    render_workflow_progress(1)
    with st.container(key="details_layout"):
        intro, form_column = st.columns([1, 1.15], gap="large")
        with intro:
            heading("Step 1 of 4", "Personalize your practice",
                    "Tell us who you are and which role you’re preparing for.")
        with form_column:
            if st.session_state.get("demo_mode"):
                st.info("Demo access — no account required. Upload a resume to continue through the full workflow.")
            with st.form("candidate_form"):
                name = st.text_input(
                    "Full name",
                    value=st.session_state.get("demo_name", ""),
                    max_chars=80,
                    placeholder="Coder",
                )
                target_role = st.text_input("Target role",
                                            value=st.session_state.get("demo_role", ""),
                                            max_chars=120, placeholder="Senior Python Developer",
                                            help="Use the job title you want to practice for.")
                submitted = st.form_submit_button("Continue →", type="primary")
    html(
        '<section class="details-guide"><p class="kicker">What happens next</p>'
        '<div class="details-guide-grid">'
        '<div>' + icon("file", 22) + '<h3>Upload your resume</h3>'
        '<p>Use a text-based PDF up to 5 MB.</p></div>'
        '<div>' + icon("target", 22) + '<h3>Review your profile</h3>'
        '<p>Check the details used to tailor your questions.</p></div>'
        '<div>' + icon("chat", 22) + '<h3>Start practicing</h3>'
        '<p>Choose text or video when available.</p></div>'
        '</div></section>'
    )
    if submitted:
        name, target_role = name.strip(), target_role.strip()
        if not 2 <= len(name) <= 80:
            st.error("Full name must be 2–80 characters.")
        elif not 2 <= len(target_role) <= 120:
            st.error("Target role must be 2–120 characters.")
        else:
            try:
                with full_screen_loader("Saving your details…"):
                    st.session_state.candidate = api_request(
                        "POST",
                        "/api/v1/candidates",
                        json={"name": name, "target_role": target_role},
                    )
                st.session_state.demo_name = ""
                st.session_state.demo_role = ""
                set_screen("resume")
                st.rerun()
            except ApiError as exc:
                st.error(str(exc))


def render_resume_upload() -> None:
    render_workflow_progress(2)
    heading("Step 2 of 4", "Upload your resume",
            "Your resume helps shape questions around your experience.")
    html('<div class="sample-tip">' + icon("file", 18)
         + '<span>Text-based PDF · Maximum 5 MB</span></div>')
    uploaded_file = st.file_uploader("Choose a PDF resume", type=["pdf"])
    st.info(
        "Your resume is processed to personalise the interview. Relevant text may be sent to Groq "
        "for AI processing. Session data is retained in the local database."
    )
    if st.button("Process resume →", type="primary", disabled=uploaded_file is None):
        if uploaded_file is None:
            return
        if uploaded_file.size > MAX_RESUME_SIZE:
            st.error("The resume must be no larger than 5 MB.")
            return
        with full_screen_loader("Preparing your resume profile…"):
            try:
                result = api_request(
                    "POST",
                    "/api/v1/resumes",
                    files={
                        "file": (
                            uploaded_file.name,
                            uploaded_file.getvalue(),
                            uploaded_file.type or "application/pdf",
                        )
                    },
                )
                st.session_state.resume_id = result["resume_id"]
                st.session_state.profile = result["profile"]
                set_screen("profile")
                st.rerun()
            except ApiError as exc:
                st.error(str(exc))


def render_profile_review() -> None:
    render_workflow_progress(3)
    heading("Step 3 of 4", "Review your profile",
            "Check the extracted details and edit anything that needs correction.")
    profile = st.session_state.profile or {}
    with st.form("profile_form"):
        summary = st.text_area("Professional summary", value=profile.get("summary", ""), height=120)
        skills_column, probes_column = st.columns(2)
        with skills_column:
            skills = st.text_area(
                "Skills (one per line)",
                value="\n".join(profile.get("skills", [])),
                height=120,
            )
        with probes_column:
            probes = st.text_area(
                "Topics to Explore (one per line)",
                value="\n".join(profile.get("areas_to_probe", [])),
                height=120,
                help="Add topics from your experience you would like to discuss.",
            )
        submitted = st.form_submit_button("Confirm profile →", type="primary")
    if submitted:
        updated = {
            **profile,
            "summary": summary.strip(),
            "skills": [value.strip() for value in skills.splitlines() if value.strip()],
            "areas_to_probe": [value.strip() for value in probes.splitlines() if value.strip()],
        }
        try:
            with full_screen_loader("Saving your profile…"):
                result = api_request(
                    "PATCH",
                    f"/api/v1/resumes/{st.session_state.resume_id}/profile",
                    json=updated,
                )
            st.session_state.profile = result["profile"]
            set_screen("setup")
            st.rerun()
        except ApiError as exc:
            st.error(str(exc))


def render_interview_setup() -> None:
    render_workflow_progress(4)
    heading("Step 4 of 4", "Choose your interview mode",
            "Select how you’d like to practice for this session.")
    mode = st.session_state.get("mode_choice", "text")
    text_card, video_card = st.columns(2)
    for column, option, symbol, title, description in (
        (text_card, "text", "chat", "Text interview", "Write your answers at your own pace."),
        (video_card, "video", "video", "Video interview",
         "Practice speaking with an AI interviewer using your microphone and camera."),
    ):
        selected = mode == option
        with column:
            with st.container(key=f"mode_{option}"):
                html(
                    '<div class="mode-info' + (' selected-mode' if selected else '') + '">'
                    + '<span class="feature-icon">' + icon(symbol) + '</span>'
                    + '<h3>' + title + '</h3><p>' + description + '</p></div>'
                )
                st.button("Selected" if selected else "Select " + option,
                          key=f"select_{option}", use_container_width=True,
                          type="primary" if selected else "secondary",
                          on_click=choose_mode, args=(option,), disabled=selected)
    video_available = False
    if mode == "video":
        try:
            configuration = api_request("GET", "/api/v1/interviews/video-configuration")
            video_available = configuration["available"]
        except ApiError as exc:
            st.error(str(exc))
        if not video_available:
            st.warning("Video practice is currently unavailable. Select Text interview to continue.")
        else:
            st.info("Allow microphone and camera access when your browser asks to join the video room.")
    candidate = st.session_state.candidate or {}
    with st.container(key="session_summary"):
        html('<div class="report-section-title">Session summary</div>')
        st.write(f"**Role:** {candidate.get('target_role', '')}")
        st.write(f"**Format:** {'Video' if mode == 'video' else 'Text'} · 6–8 questions")
        st.write("**Estimated time:** 10–20 minutes")
    st.info("Your score is practice feedback, not a hiring decision.")
    if st.button(
        "Start Interview →",
        type="primary",
        disabled=mode == "video" and not video_available,
    ):
        try:
            message = "Connecting video practice…" if mode == "video" else "Preparing your interview…"
            with full_screen_loader(message):
                result = api_request(
                    "POST",
                    "/api/v1/interviews",
                    json={"resume_id": st.session_state.resume_id, "mode": mode},
                )
                st.session_state.interview_id = result["interview_id"]
                st.session_state.video_session = None
                st.session_state.video_ending = False
                st.session_state.video_room_expanded = True
                st.session_state.video_transcript = []
                st.session_state.video_provider_status = "connecting"
                st.session_state.video_error = None
                set_screen("interview")
                if mode == "video":
                    try:
                        st.session_state.video_session = api_request(
                            "POST",
                            f"/api/v1/interviews/{result['interview_id']}/video-session",
                        )
                    except ApiError as exc:
                        st.session_state.video_error = str(exc)
            st.rerun()
        except ApiError as exc:
            st.error(str(exc))


def load_report(interview_id: str) -> None:
    with full_screen_loader("Preparing your feedback…"):
        api_request("POST", f"/api/v1/interviews/{interview_id}/complete")
        st.session_state.interview_id = interview_id
        st.session_state.report = api_request("GET", f"/api/v1/interviews/{interview_id}/report")
        set_screen("results")


def render_interview() -> None:
    interview_id = st.session_state.interview_id
    if not interview_id:
        st.error("No active interview was found.")
        return
    try:
        interview = api_request("GET", f"/api/v1/interviews/{interview_id}")
    except ApiError as exc:
        st.error(str(exc))
        return

    if interview["mode"] == "video":
        render_video_interview(interview)
        return

    candidate = st.session_state.candidate or {}
    heading("Live text practice", candidate.get("target_role") or "Interview",
            "Read each question and type your answer below.")
    total = interview["question_count"]
    answered = interview["current_question_index"]
    session_progress(answered + 1, total)
    current_question = interview.get("current_question")
    messages = list(interview["messages"])
    if current_question:
        html(
            '<section class="question-card"><span class="mini-label">'
            + icon("chat", 18) + ' Current question</span><h2>'
            + escape(str(current_question)) + '</h2></section>'
        )
        if (messages and messages[-1]["speaker"] == "assistant"
                and messages[-1]["content"] == current_question):
            messages.pop()
    if messages:
        with st.expander("Conversation history", expanded=not bool(current_question)):
            for message in messages:
                with st.chat_message("assistant" if message["speaker"] == "assistant" else "user"):
                    st.caption("Interviewer" if message["speaker"] == "assistant" else "You")
                    st.write(message["content"])

    if interview["status"] != "in_progress":
        if st.button("View report", type="primary"):
            try:
                with full_screen_loader("Loading your report…"):
                    st.session_state.report = api_request("GET", f"/api/v1/interviews/{interview_id}/report")
                set_screen("results")
                st.rerun()
            except ApiError as exc:
                st.error(str(exc))
        return

    answer = st.chat_input("Type your answer…", max_chars=5000)
    if answer:
        try:
            with full_screen_loader("Saving your answer…"):
                result = api_request(
                    "POST",
                    f"/api/v1/interviews/{interview_id}/answers",
                    json={"answer": answer, "client_turn_id": os.urandom(16).hex()},
                )
            if result["complete"]:
                load_report(interview_id)
            st.rerun()
        except ApiError as exc:
            st.error(str(exc))

    if st.button("End interview and see feedback"):
        try:
            load_report(interview_id)
            st.rerun()
        except ApiError as exc:
            st.error(str(exc))


def render_video_interview(interview: dict[str, Any]) -> None:
    interview_id = st.session_state.interview_id
    if st.session_state.video_ending:
        try:
            load_report(interview_id)
            st.session_state.video_ending = False
            st.session_state.video_session = None
            st.session_state.video_transcript = []
            st.rerun()
        except ApiError as exc:
            st.session_state.video_ending = False
            st.error(str(exc))
            return

    candidate = st.session_state.candidate or {}
    session = st.session_state.video_session
    if not session:
        heading("Live video practice", candidate.get("target_role") or "Video interview")
        st.info("The video room was not created. Retry when the provider is available.")
        video_error = st.session_state.get("video_error")
        if video_error:
            st.error(video_error)
        if st.button("Retry connection", type="primary"):
            try:
                with full_screen_loader("Connecting video practice…"):
                    st.session_state.video_session = api_request(
                        "POST",
                        f"/api/v1/interviews/{interview_id}/video-session",
                    )
                st.session_state.video_error = None
                st.rerun()
            except ApiError as exc:
                st.error(str(exc))
        if st.button("End and retrieve any available transcript"):
            st.session_state.video_ending = True
            st.rerun()
        return

    expanded = st.session_state.get("video_room_expanded", True)
    with st.container(key="video_room"):
        with st.container(key="video_room_bar"):
            title, size, feedback = st.columns([3, 1, 1])
            with title:
                marker = "video-room-expanded" if expanded else "video-room-compact"
                html(
                    f'<div class="video-room-title {marker}"><span class="mini-label">Video interview</span>'
                    + '<strong>' + escape(str(candidate.get("target_role") or "Interview room")) + '</strong></div>'
                )
            with size:
                st.button("Exit full screen" if expanded else "Full screen", key="video_room_size",
                          on_click=toggle_video_room, use_container_width=True)
            with feedback:
                get_feedback = st.button("Get feedback", key="video_get_feedback", type="primary",
                                         use_container_width=True)
        components.iframe(session["embed_url"], height=680, scrolling=False)
    if get_feedback:
        try:
            # The completion endpoint checks that the call ended and saves its transcript.
            load_report(interview_id)
            st.session_state.video_session = None
            st.session_state.video_transcript = []
            st.rerun()
        except ApiError as exc:
            if exc.status_code == 409:
                st.warning("End the call in the video player, then select Get feedback.")
            else:
                st.error(str(exc))


def render_results() -> None:
    report = st.session_state.report
    if not report:
        st.error("No saved report is available.")
        return
    heading("Practice report",
            "Interview " + ("complete" if report["completion_status"] == "complete" else "incomplete"),
            "Review your results and choose a focus for your next session.")
    html(
        '<section class="report-hero">' + score_ring(report["overall_score"], 132)
        + '<div><span class="mini-label">Overall score</span><h2>'
        + escape(str(report["performance_label"])) + '</h2>'
        + '<p>Weighted across the assessed interview criteria.</p></div></section>'
    )
    with st.container(key="report_metrics"):
        html('<div class="report-section-title">' + icon("chart", 19) + ' Score breakdown</div>'
             + '<div class="report-metric-grid">'
             + "".join(bar(str(row["criterion"]), row["percentage"], f'{row["score"]}/5')
                       for row in report["criterion_scores"]) + '</div>')

    first, second = st.columns(2)
    for column, key, title, symbol, field in (
        (first, "report_strengths", "Strengths", "check", "strengths"),
        (second, "report_priorities", "Areas to Improve", "target", "improvement_priorities"),
    ):
        with column:
            with st.container(key=key):
                html('<div class="report-section-title">' + icon(symbol, 19) + ' ' + title + '</div>'
                     + feedback_list(report[field]))
    with st.container(key="report_plan"):
        html('<div class="report-section-title">' + icon("spark", 19) + ' Practice plan</div>'
             + feedback_list(report["practice_plan"], ordered=True))
    st.caption(report["disclaimer"])

    with st.expander("Per-question feedback"):
        for item in report["question_feedback"]:
            st.markdown(f"**{item['question']}**")
            st.caption(f"Your answer: {item['answer']}")
            if item["evidence"]:
                st.write("Evidence: " + "; ".join(item["evidence"]))
            if item["strengths"]:
                st.write("What worked: " + "; ".join(item["strengths"]))
            if item["improvements"]:
                st.write("Try next: " + "; ".join(item["improvements"]))

    history, new = st.columns(2)
    with history:
        if st.button("View past reports", use_container_width=True):
            set_screen("history")
            st.rerun()
    with new:
        st.button("Start new practice", type="primary", use_container_width=True, on_click=start_practicing)


def render_history() -> None:
    heading("Session history", "Your interview reports",
            "Review reports associated with this browser session.")
    st.button("Start new practice", type="primary", on_click=start_practicing)
    try:
        items = api_request("GET", "/api/v1/interviews/history")["items"]
    except ApiError as exc:
        if exc.status_code in {401, 404}:
            st.info("No prior interview session is linked to this browser yet.")
        else:
            st.error(str(exc))
        return
    if not items:
        st.info("No previous interviews found for this browser session.")
        return
    for index, item in enumerate(items):
        with st.container(key=f"history_item_{index}"):
            st.subheader(item["target_role"])
            st.caption(f"{item['completion_status'] or item['status']} · {item['started_at'] or 'Date unavailable'}")
            st.caption(
                f"{item['answered_count']}/{item['question_count']} answers"
                + (f" · Score: {item['overall_score']}/100" if item["overall_score"] is not None else "")
            )
            button_label = "View report" if item["has_report"] else "Generate report"
            if st.button(button_label, key=f"history-{index}"):
                try:
                    load_report(item["interview_id"])
                    st.rerun()
                except ApiError as exc:
                    st.error(str(exc))


def render_auth_page(mode: str) -> None:
    is_signup = mode == "signup"
    st.button("← Back to home", key=f"{mode}_back_home", on_click=set_screen, args=("home",))
    intro, form_column = st.columns([1.1, .9], gap="large", vertical_alignment="center")
    with intro:
        html(brand())
        html(
            '<section class="auth-intro"><p class="kicker">AI Interview Coach</p>'
            + ('<h1>Make every practice session count.</h1>' if is_signup else
               '<h1>Welcome back to focused practice.</h1>')
            + '<p>Prepare with your resume, practice for your target role, and return to feedback '
            'from your interview sessions.</p>'
            '<div class="auth-benefits">'
            '<div class="auth-benefit">' + icon("file", 20)
            + '<span>Use your resume and target role to shape interview practice.</span></div>'
            '<div class="auth-benefit">' + icon("target", 20)
            + '<span>Review your extracted profile before starting an interview.</span></div>'
            '<div class="auth-benefit">' + icon("chart", 20)
            + '<span>Get a weighted score and coaching feedback after practice.</span></div>'
            '</div></section>'
        )
    with form_column:
        with st.container(key="auth_panel"):
            html(
                '<div class="auth-panel-heading"><p class="kicker">'
                + ("Create your account" if is_signup else "Your account")
                + '</p><h2>' + ("Get started" if is_signup else "Sign in")
                + '</h2><p>'
                + ("Create an account to start your interview practice." if is_signup else
                   "Enter your email and password to continue.")
                + '</p></div>'
            )
            if st.session_state.get("auth_error"):
                st.error(st.session_state.auth_error)
                st.session_state.auth_error = None

            if is_signup:
                with st.form("signup_form"):
                    name = st.text_input("Full name", max_chars=80, placeholder="Coder")
                    email = st.text_input("Email", max_chars=254, placeholder="you@example.com")
                    password = st.text_input("Password", type="password", max_chars=128,
                                             help="Use at least 10 characters.")
                    confirm_password = st.text_input("Confirm password", type="password", max_chars=128)
                    submitted = st.form_submit_button("Create account", type="primary",
                                                      use_container_width=True)
                    st.markdown('<div class="auth-divider">or</div>', unsafe_allow_html=True)
                    demo_clicked = st.form_submit_button(
                        "Try Demo without an account", use_container_width=True
                    )
                    st.markdown('<div class="auth-alternate">Already have an account?</div>',
                                unsafe_allow_html=True)
                    sign_in_clicked = st.form_submit_button(
                        "Sign in", use_container_width=True
                    )
                if demo_clicked:
                    start_demo()
                    st.rerun()
                elif sign_in_clicked:
                    set_screen("login")
                    st.rerun()
                elif submitted:
                    if password != confirm_password:
                        st.error("The passwords do not match.")
                    else:
                        try:
                            with full_screen_loader("Creating your account…"):
                                result = api_request(
                                    "POST",
                                    "/api/v1/auth/signup",
                                    json={"name": name, "email": email, "password": password},
                                )
                            complete_sign_in(result)
                            st.rerun()
                        except ApiError as exc:
                            st.error(str(exc))
            else:
                with st.form("login_form"):
                    email = st.text_input("Email", max_chars=254, placeholder="you@example.com")
                    password = st.text_input("Password", type="password", max_chars=128)
                    submitted = st.form_submit_button("Sign in", type="primary",
                                                      use_container_width=True)
                    st.markdown('<div class="auth-divider">or</div>', unsafe_allow_html=True)
                    demo_clicked = st.form_submit_button(
                        "Try Demo without an account", use_container_width=True
                    )
                    st.markdown('<div class="auth-alternate">New to Interview Coach?</div>',
                                unsafe_allow_html=True)
                    signup_clicked = st.form_submit_button(
                        "Create an account", use_container_width=True
                    )
                if demo_clicked:
                    start_demo()
                    st.rerun()
                elif signup_clicked:
                    set_screen("signup")
                    st.rerun()
                elif submitted:
                    try:
                        with full_screen_loader("Signing you in…"):
                            result = api_request(
                                "POST",
                                "/api/v1/auth/login",
                                json={"email": email, "password": password},
                            )
                        complete_sign_in(result)
                        st.rerun()
                    except ApiError as exc:
                        st.error(str(exc))


initialize_state()
if st.session_state.screen not in {"home", "login", "signup"} and st.session_state.auth_error:
    st.error(st.session_state.auth_error)
    st.session_state.auth_error = None
if st.session_state.screen not in {"home", "login", "signup"}:
    account_name = (st.session_state.auth_user or {}).get("name")
    render_app_nav(set_screen, account_name=account_name, sign_out=sign_out if account_name else None)

screen_renderers = {
    "home": lambda: render_home(
        start_practicing, set_screen, start_demo, st.session_state.auth_user
    ),
    "login": lambda: render_auth_page("login"),
    "signup": lambda: render_auth_page("signup"),
    "details": render_candidate_details,
    "resume": render_resume_upload,
    "profile": render_profile_review,
    "setup": render_interview_setup,
    "interview": render_interview,
    "results": render_results,
    "history": render_history,
}

if st.session_state.screen not in {"home", "login", "signup"}:
    if not st.session_state.auth_user and not st.session_state.demo_mode:
        set_screen("login")
        st.rerun()

screen_renderers[st.session_state.screen]()