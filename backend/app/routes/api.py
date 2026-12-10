import asyncio
import json
import secrets
from typing import Annotated

import bcrypt
import httpx
import pymupdf
from fastapi import (
    APIRouter,
    BackgroundTasks,
    Depends,
    File,
    HTTPException,
    Query,
    Request,
    Response,
    UploadFile,
)
from fastapi.responses import StreamingResponse

from ..agents import job_agent, resume_agent
from ..agents.orchestrator import (
    TERMINAL,
    Deadline,
    Workflow,
    WorkflowFailure,
    default_profile,
    new_run,
)
from ..core import auth, config, schemas
from ..core.common import now, uid, user_lock

router = APIRouter(prefix="/api")
User = Annotated[dict, Depends(auth.current_user)]
LIMIT = Annotated[int, Query(ge=1, le=100)]
OFFSET = Annotated[int, Query(ge=0)]


def db(request):
    return request.app.state.store


def owned(request, user, bucket, key="current"):
    result = db(request).get(bucket, user["id"], key)
    if result is None:
        raise HTTPException(404, "Record not found.")
    return result


def assert_idle(store, owner):
    if any(
        run["status"] not in TERMINAL
        for run in store.list("agent_runs", owner, limit=1)
    ):
        raise HTTPException(
            409,
            "A workflow is running. Wait for it to finish before changing preparation data.",
        )


def register_user(store, email, name, password, demo=False):
    user = {
        "id": uid(),
        "email": email,
        "name": name,
        "password": bcrypt.hashpw(password, bcrypt.gensalt()).decode(),
        "demo": demo,
        "created_at": now(),
    }
    if not store.put("users", email, user, create=True):
        raise HTTPException(409, "An account already exists for this email.")
    store.put("student_profiles", user["id"], default_profile(name))
    return user


DUMMY_HASH = bcrypt.hashpw(b"unused-careerpilot-password", bcrypt.gensalt())


@router.post("/auth/register", status_code=201)
def register(body: schemas.Registration, request: Request, response: Response):
    user = register_user(
        db(request),
        auth.email_key(body.email),
        body.name,
        auth.password_bytes(body.password),
    )
    auth.set_session(request, response, user)
    return {"name": user["name"], "email": user["email"], "demo": False}


@router.post("/auth/login")
def login(body: schemas.Login, request: Request, response: Response):
    user = db(request).get("users", auth.email_key(body.email))
    supplied = auth.password_bytes(body.password)
    if (
        not bcrypt.checkpw(supplied, user["password"].encode() if user else DUMMY_HASH)
        or not user
    ):
        raise HTTPException(401, "Email or password is incorrect.")
    auth.set_session(request, response, user)
    return {"name": user["name"], "email": user["email"], "demo": user["demo"]}


@router.post("/auth/demo", status_code=201)
def demo(request: Request, response: Response):
    if not config.DEMO_ENABLED:
        raise HTTPException(404, "Demo access is disabled.")
    store = db(request)
    user = register_user(
        store,
        f"demo-{uid()}@example.invalid",
        "Aarav Sharma",
        secrets.token_bytes(32),
        demo=True,
    )
    profile = {
        **default_profile(user["name"]),
        "education": "B.Tech · Electronics and Communication",
        "graduation_year": 2027,
        "skills": [
            "C++",
            "Python",
            "Data Structures and Algorithms",
            "React",
            "Node.js",
            "MongoDB",
            "Basic SQL",
        ],
        "companies": ["Product engineering teams"],
    }
    store.put("student_profiles", user["id"], profile)
    with pymupdf.open() as doc:
        page = doc.new_page()
        page.insert_text(
            (72, 72),
            "Aarav Sharma\nEducation\nB.Tech in Electronics and Communication\n\n"
            "Skills\nC++, Python, Data Structures and Algorithms, React, Node.js, MongoDB, Basic SQL\n\n"
            "Projects\nBuilt a Node.js REST API for inventory tracking with MongoDB.\n"
            "Created a React interface for inventory updates.",
        )
        resume_bytes = doc.tobytes()
    store_resume(store, user["id"], "Aarav_Demo_Resume.pdf", resume_bytes)
    sample = job_agent.sample_jobs()[0]
    store.put("jobs", user["id"], sample)
    run = new_run(store, user["id"], "prepare", True, 7)
    Workflow(store, user["id"], run, True).execute({"goal": "prepare", "duration": 7})
    auth.set_session(request, response, user)
    return {"name": user["name"], "demo": True, "id": user["id"]}


@router.post("/auth/logout")
def logout(response: Response):
    response.delete_cookie(auth.COOKIE, path="/", secure=config.SECURE_COOKIE)
    return {"ok": True}


@router.get("/auth/me")
def me(user: User):
    return user


@router.get("/profile")
def profile(request: Request, user: User):
    return owned(request, user, "student_profiles")


@router.put("/profile")
def update_profile(body: schemas.Profile, request: Request, user: User):
    store, owner = db(request), user["id"]
    data = body.model_dump(mode="json")
    with user_lock(owner):
        assert_idle(store, owner)
        old = store.get("student_profiles", owner)
        if old["role"] != data["role"]:
            store.remove("jobs", owner)
            store.remove("skills", owner)
        store.put("student_profiles", owner, data)
    return data


def store_resume(store, owner, filename, data):
    try:
        content = resume_agent.extract(data)
    except ValueError as exc:
        raise HTTPException(422, str(exc)) from None
    profile = store.get("student_profiles", owner)
    target = store.get("jobs", owner) or job_agent.role_target(profile["role"])
    resume = {
        "name": filename,
        "text": content,
        "created_at": now(),
        "result": resume_agent.analyze(content, target["required"]),
    }
    store.put("resumes", owner, resume)
    return resume


@router.post("/resume/upload")
def resume_upload(request: Request, user: User, file: Annotated[UploadFile, File()]):
    data = file.file.read(5 * 1024 * 1024 + 1)
    if len(data) > 5 * 1024 * 1024:
        raise HTTPException(413, "Resume uploads are limited to 5 MB.")
    filename = (file.filename or "resume.pdf").replace("\\", "/").split("/")[-1][-120:]
    if not filename.lower().endswith(".pdf"):
        raise HTTPException(422, "Upload a PDF resume.")
    store, owner = db(request), user["id"]
    with user_lock(owner):
        assert_idle(store, owner)
        return store_resume(store, owner, filename, data)


@router.get("/resume/results")
def resume_results(request: Request, user: User):
    return db(request).get("resumes", user["id"])


@router.get("/jobs/search")
def jobs_search(
    request: Request,
    user: User,
    q: Annotated[str, Query(max_length=100)] = "",
    location: Annotated[str, Query(max_length=100)] = "",
    experience: Annotated[str, Query(max_length=50)] = "",
    limit: LIMIT = 20,
    offset: OFFSET = 0,
):
    store, owner = db(request), user["id"]
    profile_data = store.get("student_profiles", owner)
    notice = ""
    if config.ADZUNA_APP_ID and config.ADZUNA_APP_KEY and not user["demo"]:
        try:
            listings = job_agent.fetch(q or profile_data["role"], location)
        except (httpx.HTTPError, ValueError, TypeError, KeyError):
            listings = job_agent.sample_jobs()
            notice = "The job provider is unavailable. Showing labeled example jobs."
    else:
        listings = job_agent.sample_jobs()
        notice = "Sample jobs for practice. You can also paste a real job description."
    resume_skills = (
        (store.get("resumes", owner) or {}).get("result", {}).get("skills", [])
    )
    listings = job_agent.rank(listings, profile_data["skills"] + resume_skills)
    filtered = [
        job
        for job in listings
        if (
            not q
            or job["source"] != "Sample"
            or q.lower() in f"{job['title']} {job['company']}".lower()
        )
        and (not location or location.lower() in job["location"].lower())
        and (not experience or experience.lower() in job["experience"].lower())
    ]
    for job in filtered:
        store.put("jobs", owner, job, job["id"])
    return {
        "items": filtered[offset : offset + limit],
        "notice": notice,
        "total": len(filtered),
    }


@router.post("/jobs/analyze-description")
def analyze_description(body: schemas.JobDescription, request: Request, user: User):
    store, owner = db(request), user["id"]
    job = {
        **job_agent.describe(body.title, body.description),
        "id": uid(),
        "created_at": now(),
    }
    with user_lock(owner):
        assert_idle(store, owner)
        known = store.get("student_profiles", owner)["skills"]
        known += (store.get("resumes", owner) or {}).get("result", {}).get("skills", [])
        job = job_agent.rank([job], known)[0]
        store.put("jobs", owner, job, job["id"])
        store.put("jobs", owner, job)
    return job


@router.post("/jobs/match")
def match_job(body: schemas.InterviewSession, request: Request, user: User):
    store, owner = db(request), user["id"]
    job = owned(request, user, "jobs", body.id)
    with user_lock(owner):
        assert_idle(store, owner)
        store.put("jobs", owner, job)
    return job


@router.post("/jobs/save")
def save_job(body: schemas.InterviewSession, request: Request, user: User):
    store, owner = db(request), user["id"]
    job = owned(request, user, "jobs", body.id)
    with user_lock(owner):
        existing = store.get("saved_jobs", owner, body.id)
        if existing:
            return existing
        application = {
            "id": uid(),
            "company": job["company"] or job["source"],
            "title": job["title"],
            "stage": "Saved",
            "notes": "",
            "deadline": None,
            "link": job["link"],
            "created_at": now(),
        }
        store.put("applications", owner, application, application["id"])
        store.put("saved_jobs", owner, application, body.id)
        store.put(
            "saved_jobs",
            owner,
            {"job_id": body.id, "created_at": now()},
            application["id"],
        )
        return application


def execute_background(store, owner, run, demo_mode, inputs):
    try:
        Workflow(store, owner, run, demo_mode).execute(inputs)
    except (Deadline, WorkflowFailure):
        # The workflow records a redacted failure and the last completed step.
        return


def enqueue(request, user, tasks, goal, duration=7, reason=None):
    store, owner = db(request), user["id"]
    with user_lock(owner):
        assert_idle(store, owner)
        if goal == "resume" and not store.get("resumes", owner):
            raise HTTPException(422, "Upload a resume to run this analysis.")
        run = new_run(store, owner, goal, user["demo"], duration)
        inputs = {"goal": goal, "duration": duration}
        if reason:
            inputs["reason"] = reason
        tasks.add_task(execute_background, store, owner, run, user["demo"], inputs)
    return run


@router.post("/resume/analyze", status_code=202)
def run_resume(request: Request, user: User, tasks: BackgroundTasks):
    return enqueue(request, user, tasks, "resume")


@router.get("/skills")
def skills(request: Request, user: User):
    return db(request).get("skills", user["id"])


@router.post("/skills/analyze", status_code=202)
def run_skills(request: Request, user: User, tasks: BackgroundTasks):
    return enqueue(request, user, tasks, "skills")


@router.post("/roadmap/generate", status_code=202)
def generate_roadmap(
    body: schemas.WorkflowRequest, request: Request, user: User, tasks: BackgroundTasks
):
    return enqueue(request, user, tasks, "roadmap", body.duration)


@router.post("/roadmap/regenerate", status_code=202)
def regenerate_roadmap(
    body: schemas.WorkflowRequest, request: Request, user: User, tasks: BackgroundTasks
):
    return enqueue(
        request,
        user,
        tasks,
        "roadmap",
        body.duration,
        "Regenerated on request using current skill evidence.",
    )


@router.get("/roadmap")
def get_roadmap(request: Request, user: User):
    return db(request).get("roadmaps", user["id"])


@router.get("/roadmap/history")
def roadmap_history(
    request: Request, user: User, limit: LIMIT = 30, offset: OFFSET = 0
):
    return db(request).list("roadmap_versions", user["id"], limit, offset)


@router.get("/roadmap/history/{version_id}/comparison")
def roadmap_comparison(version_id: str, request: Request, user: User):
    store, owner = db(request), user["id"]
    version = owned(request, user, "roadmap_versions", version_id)
    previous = None
    previous_id = version.get("previous_version_id")
    if previous_id:
        previous = store.get("roadmap_versions", owner, previous_id)
    elif version["version"] > 1:
        previous = store.get_roadmap_version(owner, version["version"] - 1)

    interview = version.get("interview")
    if interview:
        report = store.get("interview_results", owner, interview["session_id"])
        answer_id = interview["answer_id"]
        answer = next(
            (item for item in (report or {}).get("answers", []) if item["id"] == answer_id),
            None,
        )
        if answer is None:
            answer = store.get("interview_answers", owner, answer_id)
        interview = {
            "run_id": interview["run_id"],
            "accuracy_threshold": interview["accuracy_threshold"],
            "answer": {
                key: answer[key]
                for key in ("topic", "accuracy", "answer", "feedback", "missing_concepts")
                if key in answer
            } if answer else None,
        }

    return {"previous": previous, "interview": interview}


@router.patch("/roadmap/tasks/{task_id}")
def complete_task(task_id: str, body: schemas.TaskUpdate, request: Request, user: User):
    store, owner = db(request), user["id"]
    with user_lock(owner):
        roadmap = owned(request, user, "roadmaps")
        task = next((item for item in roadmap["tasks"] if item["id"] == task_id), None)
        if not task:
            raise HTTPException(404, "Task no longer belongs to the current roadmap.")
        task["complete"] = body.complete
        store.put("roadmaps", owner, roadmap)
        store.put("roadmap_versions", owner, roadmap, roadmap["id"])
    return task


@router.post("/agents/run", status_code=202)
def run_agents(
    request: Request,
    user: User,
    tasks: BackgroundTasks,
    body: schemas.WorkflowRequest | None = None,
):
    body = body or schemas.WorkflowRequest()
    current_duration = (db(request).get("roadmaps", user["id"]) or {}).get(
        "duration", 7
    )
    duration = (
        body.duration if "duration" in body.model_fields_set else current_duration
    )
    return enqueue(request, user, tasks, body.goal, duration)


@router.get("/agents/history")
def agent_history(request: Request, user: User, limit: LIMIT = 25, offset: OFFSET = 0):
    return db(request).list("agent_runs", user["id"], limit, offset)


@router.get("/agents/status/{run_id}")
def agent_status(run_id: str, request: Request, user: User):
    return owned(request, user, "agent_runs", run_id)


@router.post("/agents/retry/{run_id}", status_code=202)
def retry_run(run_id: str, request: Request, user: User, tasks: BackgroundTasks):
    run = owned(request, user, "agent_runs", run_id)
    if run["status"] not in {"interrupted", "failed"} or run["goal"] not in {
        "prepare",
        "skills",
        "roadmap",
        "resume",
    }:
        raise HTTPException(
            409, "Run a new preparation workflow or retry the interview action."
        )
    return enqueue(request, user, tasks, run["goal"], run["duration"])


@router.get("/agents/events/{run_id}")
def agent_events(run_id: str, request: Request, user: User):
    run = owned(request, user, "agent_runs", run_id)
    try:
        cursor = max(0, int(request.headers.get("last-event-id", "0")))
    except ValueError:
        cursor = 0
    store, owner = db(request), user["id"]

    def read_batch(after):
        current = store.get("agent_runs", owner, run["id"])
        if not current:
            return None, []
        events = [
            store.get("agent_events", owner, f"{run['id']}-{seq:03}")
            for seq in range(after + 1, current["event_count"] + 1)
        ]
        return current, [event for event in events if event]

    async def stream():
        nonlocal cursor
        while not await request.is_disconnected():
            current, events = await asyncio.to_thread(read_batch, cursor)
            if not current:
                break
            for event in events:
                cursor = event["seq"]
                yield f"id: {cursor}\nevent: activity\ndata: {json.dumps(event)}\n\n"
            if current["status"] in TERMINAL:
                yield f"event: terminal\ndata: {json.dumps(current)}\n\n"
                return
            yield ": heartbeat\n\n"
            await asyncio.sleep(0.5)

    return StreamingResponse(
        stream(),
        media_type="text/event-stream",
        headers={"Cache-Control": "no-cache", "X-Accel-Buffering": "no"},
    )


def public_session(session):
    question = session.get("question")
    info = {**session}
    info["question"] = (
        {key: value for key, value in question.items() if key != "concepts"}
        if question
        else None
    )
    return info


@router.post("/interview/start", status_code=201)
def start_interview(body: schemas.InterviewStart, request: Request, user: User):
    store, owner = db(request), user["id"]
    with user_lock(owner):
        assert_idle(store, owner)
        profile_data = store.get("student_profiles", owner)
        role = body.role or profile_data["role"]
        target = store.get("jobs", owner) if role == profile_data["role"] else None
        required = (target or job_agent.role_target(role))["required"]
        memory = store.get("agent_memory", owner) or {}
        weak = next(
            (topic for topic in memory.get("weak_topics", []) if topic in required),
            None,
        )
        topic = {
            "DSA": "Data Structures and Algorithms",
            "Behavioral": "Behavioral",
        }.get(body.kind)
        if not topic:
            topic = (
                "Advanced SQL"
                if user["demo"] and role == "Backend Developer"
                else weak
                or (
                    "Advanced SQL"
                    if "Advanced SQL" in required
                    else next(iter(required), role)
                )
            )
        session = {
            **body.model_dump(),
            "id": uid(),
            "role": role,
            "created_at": now(),
            "status": "active",
            "topic": topic,
            "answers": [],
        }
        run = new_run(store, owner, "question", user["demo"])
        result = Workflow(store, owner, run, user["demo"]).execute(
            {"goal": "question", "session": session}
        )
        session["question"] = result["next_question"]
        store.put("interview_sessions", owner, session, session["id"])
        return public_session(session)


@router.post("/interview/answer")
def answer_interview(body: schemas.InterviewAnswer, request: Request, user: User):
    store, owner = db(request), user["id"]
    if not body.answer.strip():
        raise HTTPException(422, "Enter an answer before submitting.")
    with user_lock(owner):
        assert_idle(store, owner)
        session = owned(request, user, "interview_sessions", body.id)
        if any(answer["id"] == body.question_id for answer in session["answers"]):
            return public_session(session)
        if (
            session["status"] != "active"
            or not session["question"]
            or session["question"]["id"] != body.question_id
        ):
            raise HTTPException(409, "This question is no longer active.")
        run = new_run(store, owner, "answer", user["demo"])
        output = Workflow(store, owner, run, user["demo"]).execute(
            {"goal": "answer", "session": session, "answer": body.answer.strip()}
        )
        session = output["session"]
        session["question"] = (
            output["next_question"] if len(session["answers"]) < 3 else None
        )
        session["last_run_id"] = run["id"]
        if output.get("focus"):
            session["roadmap_change"] = output["reason"]
        store.put("interview_sessions", owner, session, session["id"])
        return public_session(session)


@router.post("/interview/finish")
def finish_interview(body: schemas.InterviewSession, request: Request, user: User):
    store, owner = db(request), user["id"]
    with user_lock(owner):
        existing = store.get("interview_results", owner, body.id)
        if existing:
            return existing
        session = owned(request, user, "interview_sessions", body.id)
        if not session["answers"]:
            raise HTTPException(422, "Answer a question to generate a report.")
        previous = next(
            (
                report
                for report in store.list("interview_results", owner)
                if report["topic"] == session["topic"]
            ),
            None,
        )
        score = round(
            sum(item["score"] for item in session["answers"]) / len(session["answers"])
        )
        report = {
            "id": session["id"],
            "created_at": now(),
            "kind": session["kind"],
            "topic": session["topic"],
            "role": session["role"],
            "score": score,
            "answers": session["answers"],
            "previous_score": previous["score"] if previous else None,
            "roadmap_change": session.get("roadmap_change"),
        }
        store.put("interview_results", owner, report, body.id)
        store.put(
            "interview_sessions",
            owner,
            {**session, "status": "finished", "question": None},
            body.id,
        )
    return report


@router.get("/interview/active")
def active_interview(request: Request, user: User):
    return next(
        (
            public_session(session)
            for session in db(request).list("interview_sessions", user["id"])
            if session["status"] == "active"
        ),
        None,
    )


@router.get("/interview/history")
def interview_history(
    request: Request, user: User, limit: LIMIT = 25, offset: OFFSET = 0
):
    return db(request).list("interview_results", user["id"], limit, offset)


@router.get("/interview/results/{result_id}")
def interview_result(result_id: str, request: Request, user: User):
    return owned(request, user, "interview_results", result_id)


@router.get("/applications")
def applications(request: Request, user: User, limit: LIMIT = 100, offset: OFFSET = 0):
    return db(request).list("applications", user["id"], limit, offset)


@router.post("/applications", status_code=201)
def create_application(body: schemas.Application, request: Request, user: User):
    record = {**body.model_dump(mode="json"), "id": uid(), "created_at": now()}
    record["link"] = job_agent.safe_url(record["link"])
    db(request).put("applications", user["id"], record, record["id"])
    return record


@router.patch("/applications/{application_id}")
def update_application(
    application_id: str, body: schemas.ApplicationPatch, request: Request, user: User
):
    store, owner = db(request), user["id"]
    with user_lock(owner):
        existing = owned(request, user, "applications", application_id)
        update = body.model_dump(mode="json", exclude_unset=True)
        existing.update(
            {
                key: value
                for key, value in update.items()
                if value is not None or key == "deadline"
            }
        )
        existing["link"] = job_agent.safe_url(existing["link"] or "")
        store.put("applications", owner, existing, application_id)
    return existing


@router.delete("/applications/{application_id}")
def delete_application(application_id: str, request: Request, user: User):
    store, owner = db(request), user["id"]
    with user_lock(owner):
        if not store.remove("applications", owner, application_id):
            raise HTTPException(404, "Application not found.")
        application = store.get("saved_jobs", owner, application_id)
        if application:
            store.remove("saved_jobs", owner, application["job_id"])
            store.remove("saved_jobs", owner, application_id)
    return {"ok": True}


@router.get("/dashboard")
def dashboard(request: Request, user: User):
    store, owner = db(request), user["id"]
    plan = store.get("roadmaps", owner)
    resume = store.get("resumes", owner)
    skills_data = store.get("skills", owner)
    student = store.get("student_profiles", owner)
    jobs = job_agent.rank(
        job_agent.sample_jobs(),
        student["skills"] + (resume or {}).get("result", {}).get("skills", []),
    )
    target = store.get("jobs", owner)
    if target and target.get("id"):
        jobs = [target] + [job for job in jobs if job.get("id") != target["id"]]
    tasks = (plan or {}).get("tasks", [])
    complete = sum(task["complete"] for task in tasks)
    return {
        "profile": student,
        "demo": user["demo"],
        "resume_score": resume["result"]["score"] if resume else None,
        "skills": skills_data,
        "roadmap": plan,
        "completed_tasks": complete,
        "completion": round(100 * complete / len(tasks)) if tasks else 0,
        "jobs": jobs[:3],
        "interviews": store.list("interview_results", owner, 12)[::-1],
        "applications": store.list("applications", owner, 10),
        "activity": store.list("agent_events", owner, 5),
        "runs": store.list("agent_runs", owner, 1),
        "recommendations": [
            item["activity"]
            for item in (skills_data or {}).get("items", [])
            if item["priority"] == "High"
        ][:3],
    }


@router.get("/settings/export")
def export_data(request: Request, user: User):
    return {"account": user, "data": db(request).export(user["id"])}


@router.delete("/settings/memory")
def reset_memory(request: Request, user: User):
    store, owner = db(request), user["id"]
    with user_lock(owner):
        assert_idle(store, owner)
        store.clear(owner)
        store.put("student_profiles", owner, default_profile(user["name"]))
    return {"ok": True}


@router.delete("/settings/account")
def delete_account(request: Request, response: Response, user: User):
    store, owner = db(request), user["id"]
    with user_lock(owner):
        assert_idle(store, owner)
        store.clear(owner)
        store.remove("users", user["email"])
        response.delete_cookie(auth.COOKIE, path="/", secure=config.SECURE_COOKIE)
    return {"ok": True}
