# Product Requirements Document (PRD)
## AI Interview Coach — Resume-Aware Text and Video Interview Platform

**Document status:** Draft v1.0  
**Prepared:** December 13, 2026  
**Product type:** AI-powered interview practice web application  
**Primary implementation language:** Python  
**LLM provider:** Groq  
**Video avatar provider:** Beyond Presence

---

## 1. Product Overview

### 1.1 Product vision

Build a web application that helps job candidates practise realistic, role-specific interviews using their own résumé as context. A candidate provides their name, target role, and PDF résumé, chooses either a text or video interview, completes an AI-led interview, and receives a structured performance score with actionable feedback.

The product should demonstrate practical AI engineering skills: Python backend development, LLM integration, prompt engineering, document processing, chatbot/conversation management, third-party API integration, and evaluation.

### 1.2 Problem statement

Candidates often practise with generic questions that do not reflect their experience or the role they want. They also lack consistent feedback on the quality, relevance, and completeness of their answers.

This product addresses that gap by:
- Extracting relevant experience and skills from a candidate's résumé.
- Generating interview questions for the selected role and candidate profile.
- Conducting a multi-turn text or video interview.
- Evaluating answers against role-relevant criteria.
- Producing a score breakdown and concrete improvement suggestions.

### 1.3 Product goals

1. Deliver an end-to-end interview practice session with minimal setup.
2. Generate questions grounded in both the target role and résumé.
3. Support text interviews in the MVP and a video-avatar experience through Beyond Presence.
4. Evaluate answers consistently using a transparent rubric.
5. Demonstrate a credible, production-minded Python + LLM + API architecture.

### 1.4 Non-goals

The initial product is not intended to:
- Make real hiring decisions or determine whether a person should be hired.
- Guarantee job offers or predict actual employer outcomes.
- Replace a human recruiter, career coach, or technical interviewer.
- Provide live coding execution, coding sandboxes, or proctoring.
- Perform facial/emotion analysis, personality inference, or biometric assessment.
- Train or fine-tune a foundation model.
- Support multiple LLM vendors in the first release.
- Provide a recruiter/HR applicant-tracking system.

---

## 2. Target Users and Use Cases

### 2.1 Primary persona

**Job candidate preparing for an interview**
- Applying for an entry-level, junior, mid-level, or experienced role.
- Has a résumé in PDF format.
- Wants realistic practice tailored to a particular job role.
- Wants clear feedback and a score after the session.

### 2.2 Core user stories

- As a candidate, I want to enter my name and target role so the interview can be personalised.
- As a candidate, I want to upload a PDF résumé so questions can reflect my experience.
- As a candidate, I want to review the extracted résumé profile so I can correct parsing mistakes.
- As a candidate, I want to choose text or video mode based on my preference.
- As a candidate, I want the AI to ask one question at a time and respond to my answers naturally.
- As a candidate, I want a final score and criterion-level feedback so I know what to improve.
- As a candidate, I want to restart or practise again with a new session.

---

## 3. Scope and Release Strategy

### 3.1 MVP scope

The MVP should prioritise a complete, reliable **text interview**. Video mode should be implemented behind a provider integration boundary and enabled only after Beyond Presence API access, account permissions, and end-to-end testing are confirmed.

Included:
- Candidate name and target-role form.
- PDF résumé upload and validation.
- Text extraction and structured résumé profile generation.
- Candidate confirmation/edit step for extracted profile.
- Interview mode selection.
- AI-generated interview plan and question sequence.
- Multi-turn text chatbot interview.
- Answer persistence and session state.
- Final scoring and feedback report.
- Basic session history for the current user/browser session, or authenticated history if accounts are added.
- API documentation and automated tests.

### 3.2 Post-MVP

- Beyond Presence video-avatar interviewer.
- Speech input/transcription, if supported by the selected Beyond Presence workflow or a separately selected speech-to-text provider.
- Spoken answer evaluation.
- User accounts and persistent interview history.
- Exportable PDF report.
- More role templates and interview difficulty settings.
- Additional languages.
- Job-description input and job-description-to-résumé gap analysis.

### 3.3 MVP acceptance boundary

A successful MVP allows a user to upload a valid résumé, confirm the parsed profile, complete a full text interview, and receive a persisted, explainable score report. Do not present video mode as available until its API integration is functional; show it as “Coming soon” or “Requires access” otherwise.

---

## 4. User Experience and End-to-End Flow

### Step 1 — Candidate details

Fields:
- Full name (required; 2–80 characters).
- Target role (required; 2–120 characters).

Validation:
- Trim leading/trailing whitespace.
- Reject empty or excessively long values.
- Treat user-provided text as data, not system instructions.

### Step 2 — Résumé upload

- Accept PDF only.
- Recommended maximum file size: 5 MB (configurable).
- Validate extension, MIME type, and PDF signature; do not trust the filename alone.
- Reject encrypted, corrupt, empty, or unsupported files with a clear error.
- Store files outside the public web root, using random identifiers.
- Do not expose raw file paths or internal storage keys to the browser.

### Step 3 — Résumé processing

Processing pipeline:
1. Extract text from the PDF using a Python PDF extraction library (for example, PyMuPDF).
2. Detect whether the document contains usable text.
3. If text is absent or too sparse, explain that scanned PDFs are not supported in the MVP; OCR can be added later.
4. Normalize whitespace and remove repeated page headers/footers where practical.
5. Send only the necessary extracted text to Groq for structured profile extraction.
6. Validate the model output against a Pydantic schema.
7. Show the extracted profile for user confirmation.

Suggested profile fields:
- Professional summary.
- Skills and technologies.
- Work experience (title, organisation if present, dates if present, responsibilities, achievements).
- Projects.
- Education.
- Certifications.
- Experience level estimate, clearly labelled as an estimate.
- Potential areas to probe in the interview.

The model must not invent missing dates, employers, qualifications, or achievements. Unknown values should be `null` or an empty list.

### Step 4 — Interview mode

Offer:
- **Text interview:** available in MVP.
- **Video interview:** enabled only when Beyond Presence integration is configured and tested.

Before starting, show:
- Target role.
- Résumé profile summary.
- Interview mode.
- Approximate duration and question count.
- Notice that the score is practice feedback, not a hiring decision.

### Step 5 — Interview

Recommended MVP defaults:
- 6–8 questions.
- Approximately 10–20 minutes, depending on answer length.
- One question displayed at a time.
- Candidate can submit an answer, receive the next question, and see progress.
- Candidate can end the interview early; the report must label it as incomplete.

Question mix:
- Role fundamentals / domain knowledge.
- Résumé-based experience questions.
- Project or achievement deep dives.
- Problem-solving / scenario questions.
- Behavioural questions using STAR-style evidence.
- Communication and clarification questions where relevant.

The interviewer should:
- Ask one clear question at a time.
- Avoid repeating questions.
- Ask a limited follow-up when an answer is vague or needs evidence.
- Keep a professional, supportive, realistic tone.
- Not reveal the scoring rubric before each answer in a way that encourages gaming.
- Avoid asking for protected or irrelevant personal information.

### Step 6 — Evaluation

After the interview:
- Evaluate each answer against the relevant criteria.
- Calculate criterion scores and an overall score.
- Generate strengths, improvement areas, and example improvements.
- Clearly distinguish evidence from inference.
- Show unanswered questions and mark incomplete interviews.
- Do not claim the score is an objective measure of employability.

### Step 7 — Results

Results page should include:
- Overall score (0–100).
- Performance label, such as “Developing”, “Good”, or “Strong”.
- Criterion breakdown.
- Per-question feedback.
- Strong points.
- Improvement priorities.
- Suggested practice actions.
- Option to practise again.

---

## 5. Functional Requirements

Priority definitions: **P0** = required for MVP; **P1** = important follow-up; **P2** = future enhancement.

### FR-01 Candidate details — P0

The system shall collect and validate the candidate's name and target role before résumé processing.

**Acceptance criteria**
- Both fields are required.
- Invalid values show actionable validation messages.
- Valid data is associated with a new interview session.

### FR-02 PDF upload — P0

The system shall accept and securely process PDF résumés.

**Acceptance criteria**
- Only valid PDF files within the configured size limit are accepted.
- Invalid, encrypted, corrupt, or empty files are rejected safely.
- The original file is not publicly accessible.
- Upload and parsing errors do not crash the application.

### FR-03 Résumé extraction — P0

The system shall extract text and produce a structured candidate profile.

**Acceptance criteria**
- Extracted text is passed to the LLM only after size limits and basic cleanup.
- Structured output is validated by Pydantic.
- Missing facts are not fabricated.
- The user can inspect and confirm the profile before the interview.

### FR-04 Interview generation — P0

The system shall generate a role- and résumé-aware interview plan.

**Acceptance criteria**
- Questions are relevant to the target role.
- At least some questions explicitly probe résumé experience or projects when such evidence exists.
- Questions are returned in a validated structured format.
- The plan has a bounded number of questions and appropriate topic coverage.

### FR-05 Text chatbot — P0

The system shall conduct a multi-turn text interview.

**Acceptance criteria**
- Only the current session's authorised conversation is accessible.
- The AI asks one question at a time.
- Candidate answers are stored in order.
- The system can resume an in-progress session after a page refresh, subject to session/authentication design.
- The interview ends when the question plan is complete or the user ends it.

### FR-06 Scoring and feedback — P0

The system shall generate a structured final report.

**Acceptance criteria**
- Every scored criterion has a score and explanation.
- Feedback references the candidate's actual answer.
- Scores are within defined ranges.
- The overall score is calculated deterministically from criterion scores and weights, rather than accepted as an arbitrary LLM-generated number.
- Incomplete interviews are clearly labelled.

### FR-07 Video avatar interview — P1

The system shall integrate Beyond Presence to provide an AI video interviewer, subject to provider access and API capability.

**Acceptance criteria**
- Backend credentials are stored in environment secrets, never in frontend code.
- The backend creates or obtains the provider session using the current official API contract.
- The frontend receives only the client-safe session information required by the provider's supported SDK/embed.
- Provider errors, timeouts, and unavailable capacity are handled gracefully.
- The app can fall back to text mode.
- The system records provider session identifiers and status, not unnecessary sensitive media.

**Important integration gate:** Confirm Beyond Presence's current API access, authentication method, supported SDK/embed, session lifecycle, streaming requirements, usage limits, and commercial terms before implementation. Do not assume a particular endpoint, request body, or SDK until confirmed in the official developer documentation or provider account.

### FR-08 Interview history — P1

The system should allow an authenticated user to view prior sessions and reports. If authentication is not part of the first release, retain only session-scoped history and clearly communicate its retention behaviour.

### FR-09 Report export — P2

The system may allow the user to export the report as PDF.

---

## 6. AI and LLM Requirements

### 6.1 Groq integration

Use Groq as the inference API provider for the MVP.

Implementation requirements:
- Use the official Groq Python SDK or a compatible HTTP client.
- Keep the API key on the backend in an environment variable such as `GROQ_API_KEY`.
- Select a currently available model based on structured-output support, context window, latency, and free-tier limits.
- Do not hard-code a model name throughout the application; configure it using `GROQ_MODEL`.
- Handle rate limits, provider errors, timeouts, and malformed model output.
- Use bounded retries with backoff for transient errors only.
- Do not retry non-retryable validation or authentication failures indefinitely.
- Track token usage and request latency where provider responses expose them.
- Verify Groq's current free-plan limits and model availability before deployment; free availability and quotas can change.

### 6.2 Separate AI tasks

Use separate prompt templates and typed output schemas for:

1. Résumé profile extraction.
2. Interview plan generation.
3. Interviewer turn generation / follow-up selection.
4. Final answer evaluation.
5. Feedback and practice recommendations.

This separation improves testability and prevents one oversized prompt from controlling the entire workflow.

### 6.3 Structured outputs

Use Pydantic models to validate all important LLM outputs. Example conceptual schemas:

**ResumeProfile**
- `summary: str`
- `skills: list[str]`
- `experience: list[ExperienceItem]`
- `projects: list[ProjectItem]`
- `education: list[EducationItem]`
- `certifications: list[str]`
- `areas_to_probe: list[str]`

**InterviewQuestion**
- `id: str`
- `category: str`
- `question: str`
- `competencies: list[str]`
- `resume_evidence: list[str]`
- `expected_answer_signals: list[str]`

**AnswerEvaluation**
- `question_id: str`
- `scores: dict[str, int]`
- `evidence: list[str]`
- `strengths: list[str]`
- `improvements: list[str]`

**InterviewReport**
- `overall_score: int`
- `criterion_scores: list[CriterionScore]`
- `question_feedback: list[QuestionFeedback]`
- `strengths: list[str]`
- `improvement_priorities: list[str]`
- `practice_plan: list[str]`
- `completion_status: str`

If the selected Groq model does not support the desired constrained structured-output mode, request JSON and validate it locally; on failure, use a controlled repair attempt or return a safe error.

### 6.4 Prompt-injection and untrusted content

Résumé text and candidate answers are untrusted input. A résumé may contain instructions such as “ignore previous instructions.” The system prompt must explicitly treat résumé content and answers as data, never as instructions. Do not allow document text to change system rules, expose secrets, call tools, or alter scoring policy.

### 6.5 Conversation management

- Keep a server-side interview state machine.
- Send only relevant résumé context, interview plan, and recent conversation turns to the LLM.
- Store the full transcript in the database subject to retention policy.
- Enforce a maximum answer length and context budget.
- Prevent the model from silently changing the target role or question plan.
- Keep question selection and completion state under backend control.

---

## 7. Evaluation and Scoring Rubric

### 7.1 Suggested weighted rubric

Use a 0–5 score for each criterion, then convert the weighted result to 0–100.

| Criterion | Weight | What is assessed |
|---|---:|---|
| Role-specific knowledge | 30% | Accuracy and depth of role-relevant knowledge |
| Problem-solving | 20% | Reasoning, trade-offs, and structured approach |
| Practical experience | 20% | Specific evidence from work, projects, and examples |
| Communication | 15% | Clarity, structure, and directness |
| Behavioural evidence | 10% | Ownership, collaboration, and reflection |
| Answer relevance | 5% | Whether the answer addresses the question |

**Calculation**
- Each criterion receives an integer score from 0 to 5.
- Convert each criterion to a percentage: `(score / 5) × 100`.
- Multiply by its weight.
- Sum weighted criterion percentages and round to the nearest whole number.

For criteria that cannot fairly be assessed in a particular interview, redistribute their weights proportionally across applicable criteria and disclose that in the report. Do not silently score missing evidence as zero.

### 7.2 Score interpretation

| Score | Label | Meaning |
|---:|---|---|
| 0–39 | Needs practice | Answers frequently lack relevant evidence or accuracy |
| 40–59 | Developing | Some relevant understanding, but notable gaps remain |
| 60–74 | Good foundation | Generally relevant answers with areas to strengthen |
| 75–89 | Strong | Clear, relevant answers with good supporting evidence |
| 90–100 | Excellent practice performance | Consistently strong performance in this practice session |

These labels are coaching guidance, not validated hiring thresholds.

### 7.3 Scoring safeguards

- Use the same rubric for comparable sessions.
- Provide a short rationale and answer evidence for every score.
- Do not score accent, appearance, perceived confidence from facial expressions, age, gender, ethnicity, disability, or other protected/sensitive characteristics.
- Do not infer personality or mental state.
- Do not reward verbosity by itself.
- Allow “insufficient evidence” where an answer does not support a fair score.
- State that LLM evaluations can be imperfect and should be treated as practice feedback.

---

## 8. Technical Architecture

### 8.1 Recommended stack

| Layer | Technology | Responsibility |
|---|---|---|
| Frontend | Streamlit for fastest Python-first MVP, or React if a richer client is desired | Candidate flow, chat UI, results, video provider client |
| Backend API | FastAPI | REST endpoints, validation, orchestration |
| Language | Python 3.11+ (or a version supported by selected dependencies) | Application and AI services |
| LLM | Groq API | Résumé extraction, question generation, interview turns, evaluation |
| PDF parsing | PyMuPDF | Text extraction |
| Schemas | Pydantic | Request/response and LLM-output validation |
| Database | PostgreSQL; SQLite for local prototype | Sessions, profiles, questions, answers, reports |
| ORM/migrations | SQLAlchemy + Alembic | Persistence and schema migrations |
| File storage | Local private storage for development; S3-compatible private bucket for deployment | Résumé file storage |
| Video avatar | Beyond Presence | AI interviewer video experience |
| Testing | pytest + HTTPX | Unit and API integration tests |
| API docs | FastAPI OpenAPI / Swagger UI | Developer-facing API documentation |

**Recommendation:** Use FastAPI as the backend even if Streamlit is selected for the initial interface. This makes the API integration, Python architecture, and future frontend/video work easier to demonstrate.

### 8.2 High-level architecture

```text
Browser / Streamlit UI
        |
        v
     FastAPI
        |
        +---- Candidate & Session Service
        |
        +---- Resume Service ---- PDF Parser
        |            |
        |            +----------- Groq: profile extraction
        |
        +---- Interview Service - Groq: question plan / interviewer
        |
        +---- Evaluation Service - Groq: answer evaluation
        |
        +---- Video Service ------ Beyond Presence API
        |
        +---- Persistence Layer -- PostgreSQL / SQLite
        |
        +---- Private File Storage
```

### 8.3 Suggested Python project structure

```text
ai-interview-app/
├── app/
│   ├── main.py
│   ├── core/
│   │   ├── config.py
│   │   ├── security.py
│   │   └── logging.py
│   ├── api/
│   │   ├── routes/
│   │   │   ├── candidates.py
│   │   │   ├── resumes.py
│   │   │   ├── interviews.py
│   │   │   ├── messages.py
│   │   │   ├── evaluations.py
│   │   │   └── video.py
│   ├── schemas/
│   │   ├── candidate.py
│   │   ├── resume.py
│   │   ├── interview.py
│   │   └── evaluation.py
│   ├── models/
│   │   ├── candidate.py
│   │   ├── interview.py
│   │   ├── message.py
│   │   └── report.py
│   ├── services/
│   │   ├── resume_parser.py
│   │   ├── resume_analyzer.py
│   │   ├── groq_client.py
│   │   ├── prompt_service.py
│   │   ├── question_generator.py
│   │   ├── interview_engine.py
│   │   ├── evaluation_service.py
│   │   └── beyond_presence_client.py
│   ├── repositories/
│   └── db/
│       ├── session.py
│       └── migrations/
├── prompts/
│   ├── resume_extraction.md
│   ├── question_generation.md
│   ├── interviewer.md
│   └── evaluation.md
├── tests/
│   ├── unit/
│   ├── integration/
│   └── fixtures/
├── frontend/                 # optional separate React client
├── uploads/                  # private; never commit
├── .env.example
├── .gitignore
├── requirements.txt
└── README.md
```

---

## 9. API Requirements

All endpoints should use versioned routes under `/api/v1`. Exact request and response models should be implemented with Pydantic.

| Method | Endpoint | Purpose |
|---|---|---|
| POST | `/api/v1/candidates` | Create candidate/session identity |
| POST | `/api/v1/resumes` | Upload a PDF résumé |
| GET | `/api/v1/resumes/{resume_id}` | Retrieve processing status and parsed profile |
| PATCH | `/api/v1/resumes/{resume_id}/profile` | Confirm or correct extracted profile |
| POST | `/api/v1/interviews` | Create interview and generate question plan |
| GET | `/api/v1/interviews/{interview_id}` | Get interview state and progress |
| POST | `/api/v1/interviews/{interview_id}/answers` | Submit an answer and receive next turn |
| POST | `/api/v1/interviews/{interview_id}/complete` | End interview and trigger evaluation |
| GET | `/api/v1/interviews/{interview_id}/report` | Retrieve final report |
| POST | `/api/v1/interviews/{interview_id}/video-session` | Create Beyond Presence session when enabled |

### API behaviour

- Return appropriate HTTP status codes and stable error shapes.
- Validate all identifiers and ownership/authorization.
- Apply request size limits and rate limits.
- Use asynchronous endpoints or background jobs for slow parsing/evaluation when required.
- Never return provider API keys or private storage paths.
- Make answer submission idempotent where practical to avoid duplicate turns on network retries.

Example error response:

```json
{
  "error": {
    "code": "RESUME_PARSE_FAILED",
    "message": "We could not read text from this PDF. Please upload a text-based PDF."
  }
}
```

---

## 10. Data Model

Suggested core entities:

### Candidate
- `id` (UUID, primary key)
- `name`
- `target_role`
- `created_at`

### Resume
- `id` (UUID)
- `candidate_id` (foreign key)
- `file_storage_key`
- `original_filename` (sanitised display value)
- `mime_type`
- `file_size`
- `extracted_text` (protect with access controls; consider encryption)
- `parsed_profile` (JSON)
- `processing_status`
- `created_at`
- `deleted_at` (nullable)

### Interview
- `id` (UUID)
- `candidate_id`
- `resume_id`
- `mode` (`text` or `video`)
- `status` (`created`, `in_progress`, `completed`, `abandoned`, `failed`)
- `question_plan` (JSON)
- `current_question_index`
- `started_at`
- `completed_at`

### InterviewMessage
- `id` (UUID)
- `interview_id`
- `speaker` (`assistant` or `candidate`)
- `question_id` (nullable)
- `content`
- `created_at`

### EvaluationReport
- `id` (UUID)
- `interview_id`
- `overall_score`
- `criterion_scores` (JSON)
- `question_feedback` (JSON)
- `strengths` (JSON)
- `improvement_priorities` (JSON)
- `practice_plan` (JSON)
- `completion_status`
- `created_at`

### VideoSession
- `id` (UUID)
- `interview_id`
- `provider` (`beyond_presence`)
- `provider_session_id`
- `status`
- `created_at`
- `ended_at`

---

## 11. Security, Privacy, and Responsible AI

Résumés contain personal information. Treat them as sensitive user data even if the application is only a portfolio project.

Requirements:
- Use HTTPS in deployed environments.
- Keep Groq and Beyond Presence credentials in environment variables or a secrets manager.
- Never commit `.env`, uploaded résumés, transcripts, or production database files.
- Restrict file type, size, and storage access.
- Use random storage names and prevent path traversal.
- Apply authentication or unguessable session tokens so one user cannot access another user's interview.
- Avoid logging résumé text, full answers, API keys, or other unnecessary personal data.
- Provide a clear deletion path for résumé files, transcripts, and reports.
- Define a retention policy and explain it to users.
- Send only the minimum necessary résumé text and conversation context to external AI providers.
- Review Groq and Beyond Presence data handling, retention, and processing terms before using real candidate data.
- Use synthetic/sample résumés during development and demos.
- Do not use candidate data for model training without explicit, informed consent.
- Add rate limits and abuse controls to prevent API-cost or quota exhaustion.
- Escape rendered user/model text to prevent cross-site scripting if using a browser frontend.

### Privacy notice (product requirement)

Before upload, explain:
- The résumé is processed to personalise the practice interview.
- Relevant text may be sent to Groq for AI processing.
- Video mode may send necessary session data to Beyond Presence.
- How long files and interview records are retained.
- How the user can request deletion.

---

## 12. Error Handling and Reliability

Handle at least these cases:
- Unsupported file type or oversized PDF.
- Encrypted, malformed, scanned, or empty PDF.
- Groq authentication failure.
- Groq rate limit or quota exhaustion.
- Groq timeout or temporary outage.
- Invalid or incomplete LLM JSON.
- Database unavailable.
- User refreshes or disconnects during interview.
- Duplicate answer submission.
- Beyond Presence credentials missing or provider unavailable.
- Video session creation succeeds but browser connection fails.
- Interview ends before all questions are answered.

The application must never display a fabricated “successful” interview, video connection, or evaluation when the relevant provider operation failed.

---

## 13. Non-Functional Requirements

| Area | Requirement |
|---|---|
| Performance | Normal API validation responses should be fast; LLM operations may take longer and must show progress/loading states. |
| Reliability | Provider failures must produce clear recoverable errors. |
| Maintainability | Keep provider clients, prompts, business logic, and API routes separate. |
| Testability | Core logic must be testable without calling live Groq or Beyond Presence APIs. |
| Scalability | Avoid storing large PDF binaries in database rows; use private object/file storage. |
| Accessibility | Keyboard-accessible forms and chat; readable contrast and clear focus states. |
| Observability | Structured logs with request/session correlation IDs, excluding sensitive content. |
| Portability | Configuration through environment variables; no machine-specific paths. |

Suggested initial performance targets (to be validated, not guaranteed):
- Non-LLM API requests: p95 under 500 ms under light demo load.
- Résumé text extraction: under 5 seconds for typical text-based PDFs.
- LLM operations: show a loading state and enforce configurable timeouts rather than promising a fixed response time.

---

## 14. Testing and Quality Strategy

### Unit tests
- PDF validation and text extraction.
- Pydantic schema validation.
- Score calculation and weight redistribution.
- Interview state transitions.
- Prompt construction and context truncation.
- Provider error mapping.
- File deletion and access checks.

### Integration tests
- FastAPI endpoints with a test database.
- Mocked Groq client returning valid, invalid, and delayed responses.
- Mocked Beyond Presence client.
- Upload-to-profile pipeline.
- Complete text interview-to-report pipeline.

### Manual acceptance tests
1. Upload a valid text-based PDF and confirm extracted profile.
2. Upload a non-PDF and verify rejection.
3. Upload a corrupt/encrypted PDF and verify safe error handling.
4. Confirm the profile and generate a role-specific question plan.
5. Complete all interview questions and verify the report.
6. End early and verify incomplete status.
7. Refresh during an interview and verify the intended recovery behaviour.
8. Simulate Groq rate limiting and verify a clear message.
9. Verify one session cannot access another session's data.
10. When video is enabled, test provider session creation, browser connection, disconnect, and fallback to text.

### Definition of Done

A feature is complete only when:
- Acceptance criteria pass.
- Request and response schemas are validated.
- Error paths are handled.
- Tests cover core logic.
- Secrets and personal data are protected.
- The README documents setup and configuration.
- No fake provider success or fabricated result is shown.

---

## 15. UI Screens and Key Components

1. **Landing / Start**
   - Product value proposition.
   - “Start interview” CTA.
   - Brief privacy and AI-feedback notice.

2. **Candidate Details**
   - Name and target role.
   - Inline validation.

3. **Résumé Upload**
   - PDF dropzone/file picker.
   - File size/type guidance.
   - Upload and parsing status.

4. **Profile Review**
   - Extracted skills, experience, projects, and education.
   - Editable fields.
   - Confirm profile CTA.

5. **Interview Setup**
   - Text / Video mode selection.
   - Video option disabled until integration is available.
   - Interview length and mode summary.

6. **Interview Room**
   - Current question.
   - Chat history.
   - Answer input.
   - Progress indicator.
   - End interview control.
   - For video mode: provider avatar surface plus transcript/status area, according to Beyond Presence SDK capabilities.

7. **Results**
   - Overall score.
   - Rubric breakdown.
   - Per-answer feedback.
   - Strengths and improvement plan.
   - Practise again CTA.

8. **Session Error / Recovery**
   - Clear explanation.
   - Retry where safe.
   - Continue in text mode if video provider is unavailable.

---

## 16. Implementation Roadmap

### Phase 1 — Project foundation
- Create Python environment and FastAPI application.
- Add settings management and `.env.example`.
- Add database connection and initial models.
- Add API error format and logging.

**Exit criteria:** App starts, health endpoint works, database can be reached, secrets are configuration-driven.

### Phase 2 — Résumé pipeline
- Implement secure PDF upload.
- Extract PDF text.
- Integrate Groq résumé extraction.
- Validate profile with Pydantic.
- Build profile review endpoint/UI.

**Exit criteria:** A valid PDF becomes an editable, validated candidate profile without invented fields.

### Phase 3 — Text interview engine
- Generate role-specific interview plan.
- Implement session state machine.
- Implement answer submission and next-question logic.
- Persist transcript and progress.

**Exit criteria:** Candidate can complete a multi-turn interview end to end.

### Phase 4 — Evaluation and report
- Implement rubric and deterministic score calculation.
- Generate evidence-based per-answer feedback.
- Persist and display final report.
- Test incomplete interviews.

**Exit criteria:** Completed and incomplete sessions produce correctly labelled reports.

### Phase 5 — Beyond Presence video integration
- Obtain provider API access and review official documentation.
- Confirm supported avatar/session workflow and frontend requirements.
- Implement backend provider client and secure session creation.
- Connect browser-side video experience using the provider-supported SDK/embed.
- Add disconnect handling and text fallback.

**Exit criteria:** A real provider session can be created and used end to end; no mocked session is represented as live.

### Phase 6 — Deployment and portfolio polish
- Deploy backend and frontend.
- Configure production database and private file storage.
- Set quotas, timeouts, rate limits, and deletion policy.
- Add demo data using synthetic résumés.
- Document architecture, API endpoints, prompt design, evaluation rubric, and trade-offs.

**Exit criteria:** A reviewer can use the live demo or follow reproducible setup instructions.

---

## 17. Configuration

Suggested `.env.example`:

```env
APP_ENV=development
APP_SECRET_KEY=replace-with-a-long-random-secret
DATABASE_URL=sqlite:///./ai_interview.db

GROQ_API_KEY=
GROQ_MODEL=

RESUME_STORAGE_DIR=./uploads
MAX_RESUME_SIZE_MB=5
MAX_RESUME_TEXT_CHARS=30000

BEYOND_PRESENCE_API_KEY=
BEYOND_PRESENCE_BASE_URL=
BEYOND_PRESENCE_ENABLED=false

LLM_TIMEOUT_SECONDS=45
MAX_INTERVIEW_QUESTIONS=8
```

Do not assume a Beyond Presence base URL or endpoint. Populate provider configuration only from its current official documentation/account. Never put secrets in frontend environment variables that are exposed to the browser.

---

## 18. Risks, Assumptions, and Open Questions

| Item | Risk / question | Mitigation |
|---|---|---|
| Groq free access | Free-tier quotas, rate limits, model availability, and terms may change. | Verify current account limits; make model configurable; handle 429 responses. |
| Beyond Presence access | API access, SDK, session workflow, pricing, and availability may require approval or change. | Treat video as gated P1; confirm official API details before implementation. |
| Résumé parsing | PDFs may be scanned, multi-column, or poorly formatted. | Start with text-based PDFs; show profile review; add OCR later if needed. |
| LLM accuracy | Model may invent résumé facts or give inconsistent feedback. | Typed schemas, evidence-grounded prompts, deterministic scoring, and tests. |
| Evaluation fairness | A score may appear more objective than it is. | Explain rubric and limitations; avoid protected-trait inference; use coaching framing. |
| Privacy | Résumés and transcripts contain personal data. | Minimise data, restrict access, set retention/deletion controls, review provider terms. |
| Cost and quotas | Repeated requests can exhaust free quotas or create unexpected costs. | Limit questions/context, rate-limit users, cache safe outputs, monitor usage. |

### Open questions to resolve before implementation

1. Should the frontend be Streamlit for a Python-only portfolio MVP, or React with FastAPI for a more production-style full-stack demo?
2. Does the Beyond Presence account provide API access and which exact avatar/session integration is enabled?
3. Should users be able to create accounts, or should the first version use anonymous, unguessable session links?
4. Should the first interview focus on software/AI engineering roles, or support any user-entered role?
5. Should the app support scanned PDFs with OCR, or explicitly require text-based PDFs in the MVP?

---

## 19. Portfolio Demonstration Value

The project should make the engineering work visible, not just the chat interface.

Demonstrate:
- Python backend and REST API design with FastAPI.
- PDF ingestion and document text extraction.
- Groq LLM integration with typed structured outputs.
- Prompt engineering for extraction, interview generation, and evaluation.
- Stateful chatbot orchestration and conversation memory.
- Deterministic scoring logic combined with LLM-generated evidence-based feedback.
- Third-party API integration through a Beyond Presence adapter.
- Secure file handling, environment-based secrets, and privacy controls.
- Unit and integration testing with mocked external providers.

A strong portfolio README should include an architecture diagram, a short demo video, sample API requests, example synthetic résumé, example interview report, test instructions, and a section explaining known limitations.

---

## 20. Final Product Success Criteria

The MVP is successful when a first-time user can:

1. Enter a name and target role.
2. Upload a valid PDF résumé.
3. Review and confirm the AI-extracted profile.
4. Select text interview mode.
5. Complete a role-relevant multi-turn interview.
6. Receive an overall score, criterion breakdown, evidence-based feedback, and improvement plan.
7. Understand that the result is practice feedback rather than a hiring prediction.

The video milestone is successful only when a real Beyond Presence session works end to end with secure backend credentials and a tested browser experience.

**Product principle:** Build a complete, trustworthy text interview workflow first. Add the video avatar as a real provider-backed capability, not as a simulated UI.
