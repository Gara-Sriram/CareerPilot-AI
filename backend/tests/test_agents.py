import json

import httpx
import pytest
from app.agents import evaluator_agent, interview_agent, job_agent, roadmap_agent
from app.agents.orchestrator import Deadline, Workflow, default_profile, new_run
from app.core import config
from app.tools import llm
from conftest import signup


def test_demo_replans_and_preserves_completed_tasks(client, store):
    demo = client.post("/api/auth/demo")
    assert demo.status_code == 201
    owner = demo.json()["id"]
    first = client.get("/api/roadmap").json()
    done = first["tasks"][0]
    assert (
        client.patch(
            "/api/roadmap/tasks/" + done["id"], json={"complete": True}
        ).status_code
        == 200
    )
    session = client.post(
        "/api/interview/start", json={"difficulty": "Intermediate"}
    ).json()
    payload = {
        "id": session["id"],
        "question_id": session["question"]["id"],
        "answer": "I don't know SQL.",
    }
    answer = client.post("/api/interview/answer", json=payload).json()
    assert answer["difficulty"] == "Beginner"
    assert answer["question"]["id"] != session["question"]["id"]
    assert "Advanced SQL" in answer["roadmap_change"]
    assert answer["answers"][0]["accuracy"] == 0
    assert (
        client.post("/api/interview/answer", json=payload).json()["answers"]
        == answer["answers"]
    )
    revised = client.get("/api/roadmap").json()
    assert revised["version"] == first["version"] + 1
    assert {item["id"] for item in client.get("/api/roadmap/history").json()} == {
        first["id"],
        revised["id"],
    }
    assert revised["tasks"][0]["id"] == done["id"] and revised["tasks"][0]["complete"]
    assert (
        next(item for item in revised["tasks"] if not item["complete"])["topic"]
        == "Advanced SQL"
    )
    assert [
        step["step"]
        for step in client.get("/api/agents/status/" + answer["last_run_id"]).json()[
            "checkpoint"
        ]
    ] == ["plan", "evaluate", "decision", "skills", "roadmap", "question"]
    comparison_path = f"/api/roadmap/history/{revised['id']}/comparison"
    comparison = client.get(comparison_path).json()
    assert comparison["previous"]["id"] == first["id"]
    assert comparison["previous"]["tasks"][0]["complete"]
    assert comparison["interview"]["run_id"] == answer["last_run_id"]
    assert comparison["interview"]["accuracy_threshold"] == 50
    assert comparison["interview"]["answer"]["accuracy"] == 0
    assert comparison["interview"]["answer"]["answer"] == payload["answer"]

    follow_up = client.post(
        "/api/interview/answer",
        json={
            "id": session["id"],
            "question_id": answer["question"]["id"],
            "answer": "I am still unsure.",
        },
    ).json()
    assert follow_up["last_run_id"] != answer["last_run_id"]
    assert client.get("/api/roadmap").json()["id"] == revised["id"]
    report = client.post("/api/interview/finish", json={"id": session["id"]}).json()
    assert report["score"] < 25
    assert client.get("/api/interview/results/" + report["id"]).json() == report
    assert client.get(comparison_path).json() == comparison

    # Older snapshots can be compared by version even without interview references.
    revised.pop("previous_version_id")
    revised.pop("interview")
    store.put("roadmap_versions", owner, revised, revised["id"])
    assert client.get(comparison_path).json() == {
        "previous": comparison["previous"],
        "interview": None,
    }

    assert client.post("/api/auth/demo").status_code == 201
    assert client.get(comparison_path).status_code == 404


@pytest.mark.parametrize(
    ("kind", "text", "topic", "accuracy", "reason"),
    [
        pytest.param(
            "Technical",
            "GROUP BY aggregates into one row per customer. Windows retain each row. "
            "Use ROW_NUMBER() OVER (PARTITION BY customer_id ORDER BY created_at).",
            "Advanced SQL",
            100,
            "Advanced SQL scored 100% accuracy, meeting the 50% replanning threshold.",
            id="strong-required-sql",
        ),
        pytest.param(
            "DSA",
            "I don't know how to find the pair.",
            "Data Structures and Algorithms",
            0,
            "Data Structures and Algorithms falls outside the target's required and preferred skills.",
            id="weak-outside-target",
        ),
    ],
)
def test_interview_records_why_roadmap_replanning_was_skipped(
    client, kind, text, topic, accuracy, reason
):
    assert client.post("/api/auth/demo").status_code == 201
    before = client.get("/api/roadmap").json()
    session = client.post("/api/interview/start", json={"kind": kind}).json()
    assert session["question"]["topic"] == topic

    submission = client.post(
        "/api/interview/answer",
        json={"id": session["id"], "question_id": session["question"]["id"], "answer": text},
    ).json()
    assert submission["answers"][0]["accuracy"] == accuracy
    assert client.get("/api/roadmap").json() == before
    assert client.get("/api/roadmap/history").json() == [before]
    trace = client.get("/api/agents/events/" + submission["last_run_id"])
    assert trace.status_code == 200
    summaries = [
        json.loads(line[6:]).get("summary")
        for line in trace.text.splitlines()
        if line.startswith("data: ")
    ]
    assert f"Skipped roadmap replanning. {reason}" in summaries


def test_correct_answer_and_difficulty():
    session = {"role": "Backend Developer", "answers": [], "difficulty": "Beginner"}
    question = interview_agent.question_spec(session, "Advanced SQL")
    answer = evaluator_agent.evaluate(
        question,
        "GROUP BY aggregates into one row per customer. Windows retain each row. Use ROW_NUMBER() OVER (PARTITION BY customer_id ORDER BY created_at).",
    )
    assert answer["accuracy"] == 100
    interview_agent.adapt(session, 85)
    assert session["difficulty"] == "Intermediate"


@pytest.mark.parametrize(
    ("text", "accuracy", "evidence_quote", "missing_concept"),
    [
        pytest.param(
            "Grouping orders by customer combines the matching records into a single "
            "result for that customer. A window calculation leaves the original records "
            "in the output. For every customer separately, sort their orders from newest "
            "to oldest and assign consecutive numbers starting over for the next customer.",
            100,
            "window calculation leaves the original records",
            None,
            id="correct-paraphrase",
        ),
        pytest.param(
            "aggregate, retain, partition by, row_number, group by, window function, order by.",
            0,
            None,
            "Grouping combines multiple rows into one result per group",
            id="keyword-stuffing",
        ),
        pytest.param(
            "GROUP BY combines a customer's orders into a single summary row. "
            "A window calculation keeps every original order in the output.",
            50,
            "keeps every original order",
            "Rank orders independently within each customer",
            id="partially-correct",
        ),
        pytest.param(
            "I don\u2019t know SQL.",
            0,
            None,
            "Grouping combines multiple rows into one result per group",
            id="does-not-know",
        ),
        pytest.param(
            "GROUP BY aggregates into one row per customer. "
            "A window function does not keep every original row.",
            25,
            "GROUP BY aggregates into one row per customer",
            "Window calculations keep the original rows",
            id="negated-claim",
        ),
    ],
)
def test_sql_rubric_requires_evidence(text, accuracy, evidence_quote, missing_concept):
    session = {"role": "Backend Developer", "answers": [], "difficulty": "Beginner"}
    question = interview_agent.question_spec(session, "Advanced SQL")

    grade = evaluator_agent.evaluate(question, text)

    assert grade["accuracy"] == accuracy
    assert len(grade["concept_evidence"]) == accuracy // 25
    assert all(item["quote"] in text for item in grade["concept_evidence"])
    if evidence_quote:
        assert any(evidence_quote in item["quote"] for item in grade["concept_evidence"])
    else:
        assert sum(grade[key] for key in evaluator_agent.METRICS) == 0
    if missing_concept:
        assert missing_concept in grade["missing_concepts"]
    else:
        assert grade["missing_concepts"] == []


@pytest.mark.parametrize(
    ("difficulty", "answers", "text"),
    [
        pytest.param(
            "Intermediate",
            [],
            "Use DENSE_RANK() OVER (PARTITION BY customer_id ORDER BY order_date DESC). "
            "In the outer query, WHERE order_rank <= 2.",
            id="top-two-with-ties",
        ),
        pytest.param(
            "Advanced",
            [],
            "Try a composite index on (customer_id, order_date). Check the query plan "
            "and compare runtimes before and after adding the index.",
            id="index",
        ),
        pytest.param(
            "Beginner",
            [{"accuracy": 0}],
            "Partitioning separates rows into independent groups. "
            "Rank separately for each customer. Sort by order date and assign consecutive numbers.",
            id="adaptive-follow-up",
        ),
    ],
)
def test_sql_rubric_grades_other_question_bank_entries(difficulty, answers, text):
    session = {"role": "Backend Developer", "answers": answers, "difficulty": difficulty}
    question = interview_agent.question_spec(session, "Advanced SQL")

    grade = evaluator_agent.evaluate(question, text)

    assert grade["accuracy"] == 100
    assert len(grade["concept_evidence"]) == 4
    assert grade["missing_concepts"] == []


@pytest.mark.parametrize("days", [7, 15, 30, 60, 90])
def test_roadmap_duration_and_availability(days):
    profile = {**default_profile("Student"), "hours": 1.5}
    plan = roadmap_agent.build(profile, [], None, days, "Initial plan")
    assert len(plan["tasks"]) == days
    assert all(item["minutes"] == 90 for item in plan["tasks"])
    assert len(plan["milestones"]) == (days + 6) // 7


def test_missing_credentials_use_labeled_sample_jobs(client):
    signup(client)
    response = client.get("/api/jobs/search").json()
    assert response["items"]
    assert all(
        row["source"] == "Sample" and row["link"] == "" for row in response["items"]
    )


def test_failed_job_api_bounded_retries(client, monkeypatch):
    signup(client)
    monkeypatch.setattr(config, "ADZUNA_APP_ID", "fixture")
    monkeypatch.setattr(config, "ADZUNA_APP_KEY", "fixture")
    attempts = []

    def fail(*args):
        attempts.append(args)
        raise httpx.ConnectError("provider unavailable")

    monkeypatch.setattr(job_agent, "fetch", fail)
    run = client.post("/api/agents/run").json()
    assert len(attempts) == 2
    trace = client.get("/api/agents/events/" + run["id"]).text
    assert "retry" in trace and "fallback" in trace and "role skill catalogue" in trace


def test_model_schema_and_invalid_tool_call(monkeypatch):
    original_client = httpx.Client

    def with_response(name, arguments):
        def handler(request):
            payload = json.loads(request.content)
            assert payload["tool_choice"]["function"]["name"] == "record_question"
            return httpx.Response(
                200,
                json={
                    "choices": [
                        {
                            "message": {
                                "tool_calls": [
                                    {
                                        "function": {
                                            "name": name,
                                            "arguments": json.dumps(arguments),
                                        }
                                    }
                                ]
                            }
                        }
                    ]
                },
            )

        monkeypatch.setattr(
            llm.httpx,
            "Client",
            lambda **kwargs: original_client(
                transport=httpx.MockTransport(handler), **kwargs
            ),
        )

    with_response("invalid", {})
    with pytest.raises(llm.ModelFailure):
        llm.structured("question", {}, interview_agent.QuestionText)
    with_response("record_question", {"prompt": 17})
    with pytest.raises(llm.ModelFailure):
        llm.structured("question", {}, interview_agent.QuestionText)
    with_response("record_question", {"prompt": "How would you test this API?"})
    assert llm.structured("question", {}, interview_agent.QuestionText).prompt.endswith(
        "?"
    )


def test_invalid_model_falls_back_to_question_bank(client, monkeypatch):
    signup(client)
    monkeypatch.setattr(config, "LLM_API_KEY", "fixture")
    attempts = []

    def bad(*args):
        attempts.append(args)
        raise llm.ModelFailure()

    monkeypatch.setattr(llm, "structured", bad)
    session = client.post("/api/interview/start", json={}).json()
    assert len(attempts) == 2
    assert session["question"]["source"] == "Rubric question bank"


def test_budget_failure_records_redacted_status(store):
    owner = "deadline"
    run = new_run(store, owner, "prepare")
    with pytest.raises(Deadline):
        Workflow(store, owner, run, budget=0).execute(
            {"goal": "prepare", "duration": 7}
        )
    saved = store.get("agent_runs", owner, run["id"])
    assert saved["status"] == "failed" and not saved["checkpoint"]
    assert "deadline" in store.list("agent_events", owner)[0]["summary"]


def test_replanning_moves_overdue_tasks_into_available_days():
    from datetime import date, timedelta

    profile = default_profile("Student")
    first = roadmap_agent.build(profile, [], None, 7, "Initial plan")
    yesterday = (date.today() - timedelta(days=1)).isoformat()
    first["start_date"] = yesterday
    first["tasks"][0].update(date=yesterday, complete=True)
    revised = roadmap_agent.build(
        profile, [], first, 7, "Interview feedback", "Advanced SQL"
    )
    assert revised["tasks"][0] == first["tasks"][0]
    assert revised["tasks"][1]["date"] == date.today().isoformat()
    assert revised["tasks"][1]["topic"] == "Advanced SQL"
