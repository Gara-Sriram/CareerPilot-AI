# CareerPilot AI

**Your Autonomous AI Career Strategist**

CareerPilot AI helps students prepare for placements. It extracts evidence from a resume, compares it against a target role, plans daily practice, and adjusts the plan after a mock interview. The activity center streams the actual LangGraph execution and records why the roadmap changed.

## Quick start on Windows

Extract the ZIP into `E:\Carrier_pilot`, where `docker-compose.yml` will be at the root. Open PowerShell in that folder. With Docker Desktop running:

```powershell
Set-Location 'E:\Carrier_pilot'
Copy-Item .env.example .env
docker compose up --build -d
docker compose ps
```

Open [CareerPilot at localhost:8080](http://localhost:8080). Select **Explore live demo** to open a preloaded Backend Developer workspace. The demo uses deterministic grading and labeled sample jobs. It requires zero external API credentials. Interactive API documentation is at [localhost:8080/docs](http://localhost:8080/docs).

To stop the containers and retain the database volume:

```powershell
docker compose down
```

## Run locally without Docker

Install Python 3.11+ and Node.js 24. SQLite supplies persistent local storage when `MONGO_URL` is blank.

Backend terminal:

```powershell
Set-Location 'E:\Carrier_pilot'
Copy-Item .env.example .env
py -3.12 -m venv .venv
.\.venv\Scripts\python.exe -m pip install -r backend\requirements.txt
.\.venv\Scripts\python.exe -m uvicorn app.main:app --app-dir backend --reload
```

Use `py -3.11` if that is your installed Python version. In a second terminal:

```powershell
Set-Location 'E:\Carrier_pilot\frontend'
npm ci
npm run dev
```

Open [localhost:5173](http://localhost:5173). Vite forwards `/api` to the backend on port 8000. On macOS or Linux, use `python3 -m venv .venv` and `.venv/bin/python` where the Windows examples use the Python launcher and Scripts directory.

## Demonstrate automatic replanning

1. Enter the demo. The fictional student's PDF has already gone through PyMuPDF and the preparation workflow.
2. Complete the first Docker task on the dashboard.
3. Go to **Mock Interviews** and start a **Technical** interview for **Backend Developer**.
4. Submit `I don't know SQL.` The evaluator records low accuracy and the orchestrator sends the remaining plan through the roadmap agent.
5. Finish the interview, review the rubric, and open **My Roadmap**. Version 2 preserves the completed task and places Advanced SQL at the front of the remaining schedule.
6. Open **Agent Activity**. Select the answer workflow to inspect evaluation, route selection, roadmap publication, and the next question.

## Repository

```text
Carrier_pilot/
  backend/
    app/
      agents/       LangGraph and six specialist agents
      core/         Configuration, validation and session handling
      database/     MongoDB and SQLite persistence
      routes/       FastAPI endpoints and live activity stream
      tools/        Skill catalogue and model function-call adapter
    tests/          API and workflow tests
  frontend/
    src/
      components/   Shell and reusable controls
      pages/        Landing, onboarding and student workspace
      services/     Axios API client
    e2e/            Playwright browser flows
  docs/             Architecture, API and submission materials
  .github/          Continuous integration
  docker-compose.yml
  PROGRESS.md
```

## Configuration

| Variable | Purpose |
| --- | --- |
| `APP_ENV` | `development` for HTTP on localhost. `production` requires MongoDB and a long JWT secret and enables secure cookies. |
| `JWT_SECRET` | Set a stable random secret with at least 32 characters. Development generates a process-local secret when blank. The database survives restarts and a new login establishes a fresh session. |
| `WEB_ORIGINS` | Comma-separated exact site origins. Include scheme and port. |
| `MONGO_URL`, `MONGO_DB` | MongoDB connection string and database name. Compose supplies a local connection string for an empty URL. |
| `MONGO_USER`, `MONGO_PASSWORD` | Local Compose database credentials. Use a dedicated, least-privilege MongoDB user and explicit URL for a shared deployment. |
| `SQLITE_PATH` | Local SQLite database file used when native MongoDB configuration is blank. |
| `DEMO_ENABLED` | Enables the button's isolated fictional workspace endpoint. |
| `LLM_API_KEY`, `LLM_BASE_URL`, `LLM_MODEL` | Optional OpenAI-compatible Chat Completions endpoint supporting named function calls. Enables model-generated interview questions and rubric responses. |
| `ADZUNA_APP_ID`, `ADZUNA_APP_KEY`, `ADZUNA_COUNTRY` | Optional live job provider. With no credentials, use pasted descriptions or labeled samples. |
| `WEB_BIND`, `WEB_PORT` | Compose frontend host binding and port. Defaults to localhost port 8080. |

Generate a secret with `python -c "import secrets; print(secrets.token_hex(32))"`. Enter provider credentials in `.env`. When a provider is enabled, interview context and submitted answers may be sent to the configured model endpoint. Resume PDFs and raw resume text stay with the app.

## Tests

From the repository root in PowerShell:

```powershell
.\.venv\Scripts\python.exe -m pytest backend\tests -o pythonpath=backend -q
Set-Location frontend
npm run lint
npm run build
npm test
npx playwright install chromium
$env:CAREERPILOT_PYTHON = (Resolve-Path '..\.venv\Scripts\python.exe').Path
npm run e2e
```

Set `CAREERPILOT_TEST_MONGO_URL` to a disposable MongoDB instance to rerun the backend suite. Each test gets a randomly named database that is dropped afterward. Use `CAREERPILOT_CHROMIUM` to use a compatible system Chromium in a local Playwright run.

## Deployment

Deploy the Compose stack behind a TLS reverse proxy. Set `APP_ENV=production`, a persistent `JWT_SECRET`, the exact HTTPS origin in `WEB_ORIGINS`, and an authenticated MongoDB URL. Leave the MongoDB and API ports private. Stream `/api/agents/events/` without proxy buffering. Use a single API process because workflow ownership, rate limiting and mutation locks are process-local. The deployment guide covers operational limits and recovery.

- [Architecture, workflows and data](docs/architecture.md)
- [REST API and deployment](docs/operations.md)
- [Emergent submission and three-minute script](docs/submission.md)
- [Progress and verification](PROGRESS.md)
