"""Presentation helpers for the interview coach interface."""

from html import escape
from pathlib import Path
from contextlib import contextmanager

import streamlit as st


ICONS = {
    "brand": '<path d="M3 12h3l2-6 4 12 3-9 2 3h4"/>',
    "file": '<path d="M6 3h8l4 4v14H6z"/><path d="M14 3v5h4M9 12h6M9 16h6"/>',
    "chat": '<path d="M4 5h16v11H9l-5 4z"/><path d="M8 9h8M8 12h5"/>',
    "chart": '<path d="M4 20h16M7 16v-4M12 16V7M17 16V4"/>',
    "video": '<rect x="3" y="6" width="12" height="12" rx="2"/><path d="m15 10 6-3v10l-6-3z"/>',
    "mic": '<rect x="9" y="3" width="6" height="12" rx="3"/><path d="M6 11a6 6 0 0 0 12 0M12 17v4M9 21h6"/>',
    "check": '<path d="m5 12 4 4L19 6"/>',
    "spark": '<path d="m12 3 2.2 6.8L21 12l-6.8 2.2L12 21l-2.2-6.8L3 12l6.8-2.2z"/>',
    "target": '<circle cx="12" cy="12" r="9"/><circle cx="12" cy="12" r="5"/><circle cx="12" cy="12" r="1"/>',
}


def icon(name: str, size: int = 20) -> str:
    return (
        f'<svg class="coach-icon" width="{size}" height="{size}" viewBox="0 0 24 24" '
        'fill="none" stroke="currentColor" stroke-width="1.7" stroke-linecap="round" '
        f'stroke-linejoin="round" aria-hidden="true">{ICONS[name]}</svg>'
    )


def html(markup: str) -> None:
    st.markdown(markup, unsafe_allow_html=True)


@contextmanager
def full_screen_loader(message: str):
    """Show a blocking, accessible loading screen during a user action."""
    placeholder = st.empty()
    placeholder.markdown(
        '<div class="coach-loading" role="status" aria-live="polite">'
        '<div class="coach-loading-content">'
        '<div class="coach-loading-ring" aria-hidden="true"></div>'
        '<span class="coach-loading-brand">Interview Coach</span>'
        '<strong>' + escape(message) + '</strong>'
        '<span class="coach-loading-note">Please keep this page open.</span>'
        '</div></div>',
        unsafe_allow_html=True,
    )
    try:
        yield
    finally:
        placeholder.empty()


def install_styles() -> None:
    css = Path(__file__).with_name("coach_ui.css").read_text(encoding="utf-8")
    html(f"<style>{css}</style>")


def brand() -> str:
    return (
        '<div class="coach-brand"><span class="brand-mark">' + icon("brand", 26)
        + '</span><span>Interview <b>Coach</b></span></div>'
    )


def heading(kicker: str, title: str, description: str = "") -> None:
    html(
        '<div class="page-heading"><p class="kicker">' + escape(kicker)
        + '</p><h1>' + escape(title) + '</h1>'
        + ('<p class="page-description">' + escape(description) + '</p>' if description else "")
        + '</div>'
    )


def score_ring(score: int, size: int = 116) -> str:
    value = max(0, min(100, int(score)))
    offset = 251.327 * (1 - value / 100)
    return (
        f'<div class="score-ring" style="width:{size}px;height:{size}px" '
        f'role="img" aria-label="Score {value} out of 100">'
        '<svg viewBox="0 0 100 100" aria-hidden="true">'
        '<circle class="ring-track" cx="50" cy="50" r="40"/>'
        f'<circle class="ring-fill" cx="50" cy="50" r="40" '
        f'stroke-dasharray="251.327" stroke-dashoffset="{offset:.3f}"/></svg>'
        f'<span class="ring-value">{value}<small>/100</small></span></div>'
    )


def bar(label: str, percent: int, value: str = "") -> str:
    pct = max(0, min(100, int(percent)))
    return (
        '<div class="metric"><div class="metric-label"><span>' + escape(label)
        + '</span><b>' + escape(value or f"{pct}%") + '</b></div>'
        + f'<div class="metric-track" role="progressbar" aria-label="{escape(label, quote=True)}" '
        + f'aria-valuenow="{pct}" aria-valuemin="0" aria-valuemax="100">'
        + f'<span style="width:{pct}%"></span></div></div>'
    )


def feedback_list(items: list[str], ordered: bool = False) -> str:
    tag = "ol" if ordered else "ul"
    entries = "".join("<li>" + escape(str(item)) + "</li>" for item in items)
    return f'<{tag} class="feedback-list">{entries}</{tag}>'


def sample_report() -> str:
    return (
        '<div class="sample-shell"><div class="sample-report">'
        '<div class="sample-top"><span class="sample-icon">' + icon("chart", 19)
        + '</span><div><b>Practice report</b><small>Software engineer</small></div>'
        '<span class="sample-tag">Sample</span></div>'
        '<div class="sample-score">' + score_ring(82, 104)
        + '<div><span class="mini-label">Overall score</span><h3>Strong progress</h3>'
        '<p>Keep building on your answers.</p></div></div>'
        '<div class="sample-metrics">'
        + bar("Role knowledge", 90) + bar("Problem-solving", 80)
        + bar("Communication", 75) + '</div>'
        '<div class="sample-tip">' + icon("spark", 18)
        + '<span>Next focus · Add specific examples</span></div></div></div>'
    )


def session_progress(current: int, total: int) -> None:
    total = max(1, int(total))
    current = max(1, min(total, int(current)))
    segments = "".join(
        '<span class="done"></span>' if i <= current else '<span></span>'
        for i in range(1, total + 1)
    )
    html(
        '<div class="session-progress"><div><b>Question '
        + str(current) + ' of ' + str(total) + '</b><span>Practice session</span></div>'
        + '<div class="session-segments" aria-hidden="true">' + segments + '</div></div>'
    )
