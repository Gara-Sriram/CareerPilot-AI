# Architecture

CareerPilot AI turns preparation evidence into an evolving student-owned plan. React uses the FastAPI API for all persistent workspace data. LangGraph chooses the next specialist based on the run goal and current evidence.

```mermaid
flowchart TD
    UI["React workspace"] --> API["FastAPI"]
    API --> Graph["LangGraph coordinator"]
    API --> DB["MongoDB or SQLite"]
    Graph --> DB
    Graph --> PDF["PyMuPDF"]
    Graph --> Jobs["Adzuna or role catalogue"]
    Graph --> LLM["Optional interview model"]
    DB --> SSE["Activity event stream"]
    SSE --> UI
```

```mermaid
flowchart TD
    A["Master Orchestrator"] -->|Prepare| B{"Resume available?"}
    B -->|Yes| C["Resume Intelligence"]
    C --> D["Job Discovery"]
    B -->|No| D
    D --> E["Skill Gap Analysis"]
    A -->|Interview answer| F["Performance Evaluator"]
    F --> G{"Weak required topic?"}
    G -->|Replan| E
    G -->|Keep plan| H["Update evidence and continue"]
    E -->|Plan requested or triggered| I["Roadmap Generation"]
    I -->|Interview in progress| J["Interview Agent"]
    H --> J
    A -->|Interview start| J
```

A standalone resume run stops after resume analysis. A standalone skill run performs evidence comparison only. The graph bounds node visits, provider retries and elapsed execution. The deadline is checked between synchronous steps and network I/O has explicit timeouts. Completed-step checkpoints and events are written to storage. An interrupted run is marked during startup. Preparation runs can be retried from durable evidence in a fresh run.

## Score definitions

| Measure | Calculation |
| --- | --- |
| Resume compatibility | Required skills detected in the PDF divided by target requirements. |
| Job skill match | Required skills found in the normalized profile or resume divided by requirements extracted from the posting. |
| Placement readiness | Mean demonstrated proficiency across required skills. Missing and unverified contribute zero. |
| Interview score | Mean of accuracy, completeness, problem-solving and communication. Deterministic accuracy measures recognized concept groups. |
| Automatic roadmap change | Below 50% technical accuracy on a target skill can move that skill to the front of the remaining schedule. Completed tasks retain their IDs, dates and completion state. |

## Data model

Each MongoDB collection stores an owner identifier, a record key and a validated application payload. A unique compound index covers `(owner, key)`. A second index covers owner and descending creation time. The local SQLite fallback uses the logical bucket and the same compound identity in its primary key. The accounts collection uses normalized email to look up the password hash. Other records are scoped using the student's generated ID.

| Collection | Record purpose |
| --- | --- |
| `users` | Account identity, normalized email, bcrypt hash and demo flag |
| `student_profiles` | Role, education, self-reported skills, companies, availability and preferences |
| `resumes` | Extracted PDF text, filename, recognized sections, and compatibility evidence |
| `jobs`, `saved_jobs` | Target and discovered postings, required and preferred skills, saved application references |
| `skills` | Evidence matrix, practice estimates and readiness |
| `roadmaps`, `roadmap_versions` | Active plan, archived versions, task IDs, milestones and reasons |
| `interview_sessions`, `interview_answers`, `interview_results` | Active question, replies, individual rubric scores and completed reports |
| `applications` | Job applications, stages, links, deadlines and notes |
| `agent_memory` | Proficiency derived from answers, weak topics and latest feedback |
| `agent_runs`, `agent_events` | Status, checkpoints, run goals, tool calls, durations and decision summaries |

Tools are selected by code on the server. The model can emit only the selected interview output function, which is validated against its schema. Tool failures generate bounded retries and fallback events. Private model reasoning and credential values are omitted from activity events. Interviews are text-based. Application records are student-managed.

The UI uses React, Vite, TypeScript, Tailwind, Radix-backed Shadcn-style controls, Framer Motion, Lucide, Recharts, React Router, Axios and TanStack Query.
