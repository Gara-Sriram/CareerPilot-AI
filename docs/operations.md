# API and deployment

Interactive documentation is served at `/docs` and the schema is available at `/openapi.json`. Protected routes require the same-origin HTTP-only session cookie created by the authentication endpoints. Payload validation errors use a `detail` field and may include a list of field errors. Resource lookups are scoped to the signed-in student. Collection endpoints accept `limit` and `offset` where applicable.

| Area | API paths under `/api` |
| --- | --- |
| Auth | POST `/auth/register`, `/auth/login`, `/auth/demo`, `/auth/logout`. GET `/auth/me` |
| Profile | GET and PUT `/profile` |
| Resume | POST `/resume/upload` (multipart `file`), `/resume/analyze`. GET `/resume/results` |
| Jobs | GET `/jobs/search` with keyword, location, experience and pagination. POST `/jobs/match`, `/jobs/save`, `/jobs/analyze-description` |
| Skills | GET `/skills`. POST `/skills/analyze` |
| Roadmap | GET `/roadmap` and `/roadmap/history`. POST `/roadmap/generate`, `/roadmap/regenerate`. PATCH `/roadmap/tasks/{task_id}` |
| Interview | POST `/interview/start`, `/interview/answer`, `/interview/finish`. GET `/interview/active`, `/interview/history`, `/interview/results/{id}` |
| Agents | POST `/agents/run`, `/agents/retry/{run_id}`. GET `/agents/status/{run_id}`, `/agents/history`, `/agents/events/{run_id}` |
| Dashboard | GET `/dashboard` |
| Applications | GET and POST `/applications`. PATCH and DELETE `/applications/{id}` |
| Personal data | GET `/settings/export`. DELETE `/settings/memory`, `/settings/account` |
| Health | GET `/health` |

Preparation mutations return HTTP 202 with the run ID. Subscribe to `/api/agents/events/{run_id}` with browser EventSource. The stream includes sequenced `activity` events, accepts `Last-Event-ID`, and emits `terminal` when the run completes, fails or is interrupted.

```json
{"goal":"prepare","duration":7}
```

Interview answers include the active question ID so a repeated submission can return the existing response.

```json
{"id":"session-id","question_id":"current-question-id","answer":"My explanation…"}
```

## Deploy

1. Create an authenticated MongoDB database and use a dedicated application credential. Escape special characters in MongoDB connection strings.
2. Configure the HTTPS site origin, a stable JWT secret, `APP_ENV=production`, and `MONGO_URL`.
3. Build and start `docker compose up --build -d`. Put the frontend behind the same-origin TLS proxy and allow SSE streaming without buffering.
4. Check `/api/health`, then exercise a login and a short demo workflow. Back up and restore-test your MongoDB deployment before accepting student data.
5. Keep a single API process for the current architecture. An interrupted job shows a retry action in the activity center.

### Deploy the GitHub repository to Render

Import the root `render.yaml` as a Render Blueprint. It builds the React app and FastAPI service into one Docker image, with one API worker and the frontend and API on the same HTTPS origin. The Blueprint creates a signing secret and asks for `MONGO_URL` in the Render dashboard. Connect an authenticated MongoDB database and allow the Render service's outbound addresses at the database provider.

Render supplies the default public origin. If you use a custom domain, set `WEB_ORIGINS` to the exact HTTPS origin or comma-separated origins. After the service starts, check `/api/health` and use **Explore live demo** to verify the interview, roadmap, and Agent Activity flow.

## Current limits

- PDF extraction requires selectable text. Scanned pages need OCR before upload.
- The skill analyser uses a curated role catalogue. It groups common aliases and looks for recognizable resume headings. Newly invented or unusually phrased technologies may need explicit review.
- Deterministic interviews look for evidence of key concepts. They are practice aids and do not measure all forms of technical competence. When a model is enabled, its rubric scores can also vary.
- Live job results require credentials and provider coverage for the selected geography. Pasted descriptions and sample listings are available without credentials.
- The demo creates a fresh fictional workspace per launch. Demo credentials are generated per workspace. Use a registered account for long-term access.
- Notifications are in-app. Preparation uses a single API worker with in-process execution. Cross-process scheduling, OAuth, email verification, OCR and voice interviews are future extensions.
