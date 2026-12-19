from app.schemas.resume import ResumeProfile
from app.services import resume_analyzer


RESUME_TEXT = """Contact uzairrazagmail.com www.linkedin.com/in/iamuzairraza
I am a MERN Stack Developer with strong hands-on experience in building modern web and mobile applications.
I have a solid foundation in HTML, CSS, and JavaScript (ES6+), strengthened by Advanced JavaScript, which has enhanced my problem-solving abilities and code efficiency.
On the frontend, I work with React.js to develop scalable and dynamic web applications, and React Native (Expo) for cross-platform mobile app development.
On the backend, I have practical experience with Node.js, Express.js, MongoDB, and Supabase for backend services and database integration.
In addition to full-stack development, I have also explored Agentic AI development, where I learned and worked with Python, LangChain, n8n, and VAPI to build AI-powered workflows, automation systems, and intelligent conversational solutions.
I am passionate about developing user-friendly applications, and I continuously upgrade my skills to stay aligned with modern full-stack and AI development practices.
Technical SkillsFrontend: HTML, CSS, JavaScript (ES6+), React.js, Tailwind CSS
"""


def test_profile_schema_rejects_invented_extra_fields():
    profile = ResumeProfile.model_validate({
        "summary": "",
        "skills": ["Python"],
        "experience": [],
        "projects": [],
        "education": [],
        "certifications": [],
        "experience_level_estimate": None,
        "areas_to_probe": [],
    })
    assert profile.skills == ["Python"]


def test_fallback_profile_extracts_summary_and_full_mern_skills(monkeypatch):
    class UnconfiguredGroq:
        configured = False

    monkeypatch.setattr(resume_analyzer, "GroqClient", UnconfiguredGroq)

    profile, usage = resume_analyzer.analyze_resume(RESUME_TEXT)

    assert usage == {}
    assert profile["summary"].startswith("I am a MERN Stack Developer")
    assert "continuously upgrade my skills" in profile["summary"]
    assert "Contact" not in profile["summary"]
    assert "linkedin" not in profile["summary"].lower()
    assert "Technical Skills" not in profile["summary"]
    assert {
        "HTML", "CSS", "JavaScript", "React.js", "React Native", "Expo",
        "Tailwind CSS", "Node.js", "Express.js", "MongoDB", "Supabase",
        "Python", "LangChain", "n8n", "Vapi",
    }.issubset(set(profile["skills"]))


def test_groq_profile_is_enriched_with_resume_skills_and_clean_summary(monkeypatch):
    class GroqWithPoorSummary:
        configured = True

        def chat_json(self, *args, **kwargs):
            return {
                "summary": "Contact uzairrazagmail.com www.linkedin.com/in/iamuzairraza",
                "skills": ["React.js"],
                "experience": [],
                "projects": [],
                "education": [],
                "certifications": [],
                "experience_level_estimate": None,
                "areas_to_probe": [],
            }, {}

    monkeypatch.setattr(resume_analyzer, "GroqClient", GroqWithPoorSummary)

    profile, _ = resume_analyzer.analyze_resume(RESUME_TEXT)

    assert profile["summary"].startswith("I am a MERN Stack Developer")
    assert "Tailwind CSS" in profile["skills"]
    assert "React Native" in profile["skills"]
