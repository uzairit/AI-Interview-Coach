# AI Interview Coach

AI Interview Coach is a resume-aware interview practice app. It combines a Streamlit user interface with a FastAPI service, and supports text interviews plus optional Beyond Presence video interviews.

## Features

- Create an account and sign in with an email and password. Passwords are stored as salted PBKDF2 hashes; sign-in sessions expire and can be revoked.
- Try the standard candidate flow from the landing or login page without creating an account. Demo pre-fills a sample name and role; it does not provide a preloaded interview or report, and a resume is still required.
- Upload and parse a PDF resume, review the extracted profile, and practice with role-aware questions.
- Complete a stateful text interview with saved resume and transcript data, then review complete or incomplete interview feedback and previous sessions.
- Generate rubric-based, weighted evaluations with exact answer evidence. When Groq is unavailable, deterministic fallback scoring recognizes supported paraphrases and does not award points for answer length alone.
- Optionally conduct a Beyond Presence video interview with provider-native call controls.

## Requirements

- Python 3.11 or newer
- A Groq API key for AI-powered extraction, question generation, and evaluation. Deterministic fallback behavior is available when Groq is not configured.
- Beyond Presence credentials only if video interviews are needed

## Setup

Run these commands from the project directory in PowerShell:

```powershell
python -m venv .venv
.venv\Scripts\Activate.ps1
python -m pip install -r requirements.txt
```

Create a `.env` file in the project root and add the optional provider settings you need:

```dotenv
APP_ENV=development
GROQ_API_KEY=
GROQ_MODEL=llama-3.3-70b-versatile
BEYOND_PRESENCE_ENABLED=false
BEY_API_KEY=
BEY_AVATAR_ID=
BEY_EXTERNAL_LLM_API_ID=
```

The app uses SQLite at `sqlite:///./ai_interview.db` by default and stores uploaded resumes in `./uploads`. Do not commit `.env`, the database, or uploaded files.

## Hosted persistence

For hosted deployments, the backend can use PostgreSQL and Supabase Storage instead of local SQLite and the local filesystem. Configure these values in the hosting provider's secret/environment-variable dashboard, not in source control:

```dotenv
DATABASE_URL=postgresql://...
RESUME_STORAGE_BACKEND=supabase
SUPABASE_URL=https://your-project.supabase.co
SUPABASE_SERVICE_ROLE_KEY=your-server-only-service-role-key
SUPABASE_STORAGE_BUCKET=resumes
```

Create a **private** Supabase Storage bucket named `resumes` (or set `SUPABASE_STORAGE_BUCKET` to the bucket name you chose). The service-role key grants elevated storage access; keep it only in the backend environment and never expose it to Streamlit/browser code. The backend uses PostgreSQL through psycopg and uploads resume PDFs to the configured bucket. Local SQLite and `./uploads` remain the defaults for development.

`SUPABASE_STORAGE_BUCKET` defaults to `resumes`. `GROQ_API_KEY` is optional and enables the AI provider; without it, supported fallback behavior is used. Video-provider settings are optional. `APP_SECRET_KEY` is defined in application configuration but is not currently read by backend services.

The Supabase Free plan has usage limits and may pause projects after inactivity. Configure the Render service and Supabase project in their dashboards before using these settings; no provider resources or secrets are created by this repository.

Start the API in one PowerShell terminal:

```powershell
uvicorn app.main:app --reload
```

Start the Streamlit frontend in a second terminal:

```powershell
streamlit run streamlit_app.py
```

Open the Streamlit URL shown in the terminal (usually `http://localhost:8501`). API documentation is available at `http://127.0.0.1:8000/docs`. If the API uses a different address, set `API_BASE_URL` in the Streamlit terminal before starting it:

```powershell
$env:API_BASE_URL = "http://127.0.0.1:8000"
streamlit run streamlit_app.py
```

## Optional video interviews

Video mode is disabled by default. To enable it, configure `BEYOND_PRESENCE_ENABLED=true`, `BEY_API_KEY`, `BEY_AVATAR_ID`, and `BEY_EXTERNAL_LLM_API_ID`.

The external LLM ID refers to an OpenAI-compatible configuration created in Beyond Presence Studio. For Groq, configure that provider entry with base URL `https://api.groq.com/openai/v1`, your Groq API key, and the model in `GROQ_MODEL`. The provider stores that key; this application does not send it directly to the video agent. `BEYOND_PRESENCE_BASE_URL` defaults to `https://api.bey.dev/v1`.

The app embeds the Beyond Presence Managed Agent room at `https://bey.chat/{agent-id}`. Use the provider's in-call controls for the microphone, camera, and call ending. The transcript display can be hidden without disabling provider transcript collection. Refresh call status after ending the call, then generate the report. Custom LiveKit room APIs require a Growth plan or higher.

## API

All application endpoints are under `/api/v1`:

| Method | Endpoint | Purpose |
|---|---|---|
| `POST` | `/candidates` | Create candidate details |
| `POST` | `/auth/signup` | Create an account |
| `POST` | `/auth/login` | Sign in |
| `GET` | `/auth/me` | Get the current account |
| `POST` | `/auth/logout` | Revoke the current session |
| `POST` | `/resumes` | Upload a resume |
| `GET` | `/resumes/{resume_id}` | Get a resume |
| `PATCH` | `/resumes/{resume_id}/profile` | Update the reviewed resume profile |
| `POST` | `/interviews` | Start an interview |
| `GET` | `/interviews/{interview_id}` | Get interview state |
| `POST` | `/interviews/{interview_id}/answers` | Submit an answer |
| `POST` | `/interviews/{interview_id}/complete` | Complete an interview |
| `GET` | `/interviews/{interview_id}/report` | Get the interview report |
| `GET` | `/interviews/video-configuration` | Get video-mode availability |
| `POST` | `/interviews/{interview_id}/video-session` | Create a video session |
| `GET` | `/interviews/{interview_id}/video-session` | Get video-session status |

## Tests

Run the test suite from the project root:

```powershell
python -m pytest
```

## Privacy and limitations

- Uploaded resumes are stored under the configured upload directory with random filenames. Resume content and interview answers may be sent to Groq when using AI features.
- Video-mode audio is processed by Beyond Presence. Its transcript is stored in the local database and used for evaluation.
- Interview data and history remain associated with the existing interview-session cookie; signing in does not currently link that data to an account.
- Reports are coaching guidance and should not be used as hiring decisions.
