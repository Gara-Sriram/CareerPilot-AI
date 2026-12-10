from app.agents.orchestrator import new_run
from app.core import auth, config
from app.core.common import uid
from conftest import signup
from fastapi.testclient import TestClient


def test_registration_login_and_session_cookie(client):
    assert client.get("/api/profile").status_code == 401
    registration = signup(client)
    assert registration.status_code == 201
    assert "httponly" in registration.headers["set-cookie"].lower()
    assert "password" not in client.get("/api/auth/me").json()
    assert signup(client, "STUDENT@example.test").status_code == 409
    client.post("/api/auth/logout")
    assert client.get("/api/dashboard").status_code == 401
    assert (
        client.post(
            "/api/auth/login",
            json={"email": "student@example.test", "password": "bad-password"},
        ).status_code
        == 401
    )
    assert (
        client.post(
            "/api/auth/login",
            json={"email": "student@example.test", "password": "career/testing-123"},
        ).status_code
        == 200
    )
    client.cookies.clear()
    client.cookies.set(auth.COOKIE, "invalid.jwt.signature")
    assert client.get("/api/auth/me").status_code == 401


def test_cross_origin_write_rejected(client):
    response = client.post(
        "/api/auth/demo", headers={"Origin": "https://untrusted.example"}
    )
    assert response.status_code == 403


def test_origin_and_profile_validation(client):
    signup(client)
    record = client.get("/api/profile").json()
    record.update(role="Embedded Systems Engineer", hours=3)
    assert (
        client.put(
            "/api/profile", json=record, headers={"Origin": config.ORIGINS[0]}
        ).status_code
        == 200
    )
    assert client.put("/api/profile", json={**record, "hours": 24}).status_code == 422
    assert client.get("/api/profile").json()["hours"] == 3


def test_resume_rejects_invalid_and_reads_real_pdf(client, pdf):
    signup(client)
    too_large = b"%PDF-1.7" + bytes(5 * 1024 * 1024)
    assert (
        client.post(
            "/api/resume/upload",
            files={"file": ("x.pdf", too_large, "application/pdf")},
        ).status_code
        == 413
    )
    assert (
        client.post(
            "/api/resume/upload",
            files={"file": ("x.pdf", b"%PDF-broken", "application/pdf")},
        ).status_code
        == 422
    )
    assert (
        client.post(
            "/api/resume/upload", files={"file": ("x.txt", pdf, "text/plain")}
        ).status_code
        == 422
    )
    upload = client.post(
        "/api/resume/upload", files={"file": ("resume.pdf", pdf, "application/pdf")}
    )
    assert upload.status_code == 200
    assert "MongoDB" in upload.json()["result"]["skills"]
    assert (
        "Inventory management"
        in client.get("/api/resume/results").json()["result"]["sections"]["projects"]
    )
    response = client.post("/api/agents/run", json={"duration": 15})
    assert response.status_code == 202
    status = client.get("/api/agents/status/" + response.json()["id"]).json()
    assert [step["step"] for step in status["checkpoint"]] == [
        "plan",
        "resume",
        "jobs",
        "skills",
        "roadmap",
    ]


def test_conditional_graph_and_sse(client):
    signup(client)
    assert client.post("/api/resume/analyze").status_code == 422
    response = client.post("/api/skills/analyze")
    run_id = response.json()["id"]
    status = client.get("/api/agents/status/" + run_id).json()
    assert [step["step"] for step in status["checkpoint"]] == ["plan", "skills"]
    events = client.get("/api/agents/events/" + run_id)
    assert events.status_code == 200
    assert "text/event-stream" in events.headers["content-type"]
    assert "event: terminal" in events.text
    assert (
        "Skill Gap Analysis" in events.text and "Roadmap Generation" not in events.text
    )
    replay = client.get(
        "/api/agents/events/" + run_id,
        headers={"Last-Event-ID": str(status["event_count"])},
    )
    assert "event: activity" not in replay.text


def test_job_description_and_saved_application(client):
    signup(client)
    job = client.post(
        "/api/jobs/analyze-description",
        json={
            "title": "Platform Engineer",
            "description": "Required: Python, Docker and 2 years experience. Preferred: Terraform.",
        },
    ).json()
    assert set(job["required"]) == {"Python", "Docker"}
    assert job["preferred"] == ["Terraform"]
    assert "2 years" in job["experience"]
    assert client.post("/api/jobs/match", json={"id": job["id"]}).status_code == 200
    saved = client.post("/api/jobs/save", json={"id": job["id"]}).json()
    assert (
        client.post("/api/jobs/save", json={"id": job["id"]}).json()["id"]
        == saved["id"]
    )
    updated = client.patch(
        "/api/applications/" + saved["id"],
        json={"stage": "Interview", "link": "javascript:alert(1)"},
    ).json()
    assert updated["stage"] == "Interview" and updated["link"] == ""
    assert client.delete("/api/applications/" + saved["id"]).status_code == 200
    assert (
        client.post("/api/jobs/save", json={"id": job["id"]}).json()["id"]
        != saved["id"]
    )


def test_isolation(client, app):
    signup(client)
    app_id = client.post(
        "/api/applications", json={"title": "Backend", "company": "Sample Inc"}
    ).json()["id"]
    run_id = client.post("/api/agents/run").json()["id"]
    session = client.post("/api/interview/start", json={}).json()
    with TestClient(app) as other:
        signup(other, "other@example.test")
        assert other.get("/api/applications").json() == []
        assert (
            other.patch(
                "/api/applications/" + app_id, json={"stage": "Applied"}
            ).status_code
            == 404
        )
        assert other.get("/api/agents/events/" + run_id).status_code == 404
        assert (
            other.post(
                "/api/interview/answer",
                json={
                    "id": session["id"],
                    "question_id": session["question"]["id"],
                    "answer": "Response",
                },
            ).status_code
            == 404
        )


def test_memory_persists_after_restart_and_can_be_deleted(client, store):
    from app.main import create_app

    signup(client)
    client.post("/api/roadmap/generate", json={})
    with TestClient(create_app(store)) as restarted:
        restarted.post(
            "/api/auth/login",
            json={"email": "student@example.test", "password": "career/testing-123"},
        )
        assert restarted.get("/api/roadmap").json()["version"] == 1
        export = restarted.get("/api/settings/export").json()
        assert export["data"]["agent_runs"] and "password" not in export["account"]
        assert restarted.delete("/api/settings/memory").status_code == 200
        assert restarted.get("/api/roadmap").json() is None
        assert restarted.delete("/api/settings/account").status_code == 200
        assert restarted.get("/api/auth/me").status_code == 401
        assert (
            restarted.post(
                "/api/auth/login",
                json={
                    "email": "student@example.test",
                    "password": "career/testing-123",
                },
            ).status_code
            == 401
        )


def test_restart_marks_interrupted_runs_and_retries(client, store):
    from app.main import create_app

    signup(client)
    user = client.get("/api/auth/me").json()
    queued = new_run(store, user["id"], "prepare")
    finished = new_run(store, uid(), "prepare")
    with TestClient(create_app(store)) as restarted:
        restarted.post(
            "/api/auth/login",
            json={"email": "student@example.test", "password": "career/testing-123"},
        )
        assert (
            restarted.get("/api/agents/status/" + queued["id"]).json()["status"]
            == "interrupted"
        )
        assert (
            "server restarted"
            in restarted.get("/api/agents/events/" + queued["id"]).text
        )
        assert restarted.get("/api/agents/status/" + finished["id"]).status_code == 404
        retry = restarted.post("/api/agents/retry/" + queued["id"]).json()
        assert (
            restarted.get("/api/agents/status/" + retry["id"]).json()["status"]
            == "completed"
        )
