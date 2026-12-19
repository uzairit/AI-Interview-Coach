"""Landing page and navigation for Interview Coach."""

import streamlit as st

from coach_ui import brand, html, icon, sample_report


def render_app_nav(set_screen, account_name=None, sign_out=None) -> None:
    with st.container(key="coach_nav"):
        if account_name and sign_out:
            logo, home, reports, account = st.columns([3, 1, 1, 1.3])
        else:
            logo, home, reports = st.columns([3, 1, 1])
        with logo:
            html(brand())
        with home:
            if st.button("Home", key="app_home", use_container_width=True):
                set_screen("home")
                st.rerun()
        with reports:
            if st.button("Reports", key="app_reports", use_container_width=True):
                set_screen("history")
                st.rerun()
        if account_name and sign_out:
            with account:
                st.button(
                    "Sign out",
                    key="app_sign_out",
                    use_container_width=True,
                    on_click=sign_out,
                )


def render_home(start_practicing, set_screen, start_demo, account=None) -> None:
    with st.container(key="landing_nav"):
        logo, links, login, demo = st.columns([2, 2.4, .8, 1])
        with logo:
            html(brand())
        with links:
            html(
                '<nav class="landing-links" aria-label="Main navigation">'
                '<a href="#features">Features</a><a href="#how-it-works">How it works</a>'
                '<a href="#feedback">Feedback</a></nav>'
            )
        with login:
            st.button(
                "Account" if account else "Log in",
                key="landing_login",
                use_container_width=True,
                on_click=start_practicing if account else set_screen,
                args=() if account else ("login",),
            )
        with demo:
            st.button(
                "Try Demo",
                key="landing_demo",
                type="primary",
                use_container_width=True,
                on_click=start_demo,
            )

    copy, preview = st.columns([1.05, .95], gap="large", vertical_alignment="center")
    with copy:
        html(
            '<section class="hero-copy"><p class="kicker">Resume-aware interview practice</p>'
            '<h1>Practice for your<br><span>next interview.</span></h1>'
            '<p class="hero-description">Practice for your target role with questions shaped by your resume. '
            'Get focused feedback and a clear plan for your next session.</p></section>'
        )
        with st.container(key="hero_actions"):
            primary, secondary = st.columns([1.1, 1])
            with primary:
                st.button("Start practice →", key="hero_start", type="primary",
                          use_container_width=True, on_click=start_practicing)
            with secondary:
                st.button("Try Demo", key="hero_demo", use_container_width=True, on_click=start_demo)
        html('<div class="hero-meta"><span>Text or video</span><span>6–8 questions</span><span>Personalized feedback</span></div>')
    with preview:
        html(sample_report())

    features = [
        ("file", "Your experience", "Upload a resume and review the profile used to tailor your questions."),
        ("chat", "Focused practice", "Work through role-specific questions in a text or configured video session."),
        ("chart", "Actionable feedback", "Review your score, answer-level insights and priorities for improvement."),
    ]
    cards = "".join(
        '<article class="feature-card"><span class="feature-icon">' + icon(symbol)
        + '</span><h3>' + title + '</h3><p>' + description + '</p></article>'
        for symbol, title, description in features
    )
    html(
        '<section class="landing-section" id="features"><p class="kicker">Features</p>'
        '<h2>Everything for a focused practice session.</h2>'
        '<div class="feature-cards">' + cards + '</div></section>'
    )
    steps = [
        ("Add your details", "Enter your name and target role, then upload a PDF resume."),
        ("Review your profile", "Correct the summary, skills and areas to explore."),
        ("Practice", "Choose text or video and answer your interview questions."),
        ("Review feedback", "See your score and use the practice plan to improve."),
    ]
    step_cards = "".join(
        '<article class="process-card"><span class="step-chip">' + f"{i:02}"
        + '</span><h3>' + title + '</h3><p>' + description + '</p></article>'
        for i, (title, description) in enumerate(steps, 1)
    )
    html(
        '<section class="landing-section" id="how-it-works"><p class="kicker">How it works</p>'
        '<h2>From resume to report in four steps.</h2>'
        '<div class="process-grid">' + step_cards + '</div></section>'
    )
    html(
        '<section class="landing-section" id="feedback"><p class="kicker">Your feedback</p>'
        '<h2>Know what to practice next.</h2>'
        '<p class="page-description">Your report brings together a weighted score, strengths, '
        'areas to improve and feedback on individual answers. Return to past reports from your browser session.</p>'
        '</section>'
    )
    start, reports = st.columns(2)
    with start:
        st.button("Start practice →", key="footer_start", type="primary", on_click=start_practicing)
    with reports:
        st.button("View past reports", key="landing_reports", on_click=set_screen, args=("history",))
    html('<footer class="landing-footer">Interview Coach · Practice feedback is guidance and should not be used for hiring decisions.</footer>')


def render_workflow_progress(current_step: int) -> None:
    labels = ("Personal Details", "Upload Resume", "Profile Review", "Choose Interview Mode")
    items = []
    for number, label in enumerate(labels, 1):
        state = "complete" if number < current_step else "current" if number == current_step else ""
        current = ' aria-current="step"' if number == current_step else ""
        chip = icon("check", 15) if number < current_step else str(number)
        items.append(
            f'<div class="workflow-step {state}"{current}><span class="step-chip">{chip}</span>'
            f'<span>{label}</span></div>'
        )
    html('<nav class="workflow" aria-label="Interview setup progress">' + "".join(items) + '</nav>')
