import time
from typing import TypedDict

from langgraph.graph import END, START, StateGraph

from ..core import config
from ..core.common import now, uid, user_lock
from ..tools import llm
from . import (
    evaluator_agent,
    interview_agent,
    job_agent,
    resume_agent,
    roadmap_agent,
    skill_gap_agent,
)

TERMINAL = {"completed", "failed", "interrupted"}
INTERVIEW_REPLAN_THRESHOLD = 50
LABELS = {
    "plan": "Master Orchestrator",
    "resume": "Resume Intelligence",
    "jobs": "Job Discovery",
    "skills": "Skill Gap Analysis",
    "roadmap": "Roadmap Generation",
    "question": "Interview Agent",
    "evaluate": "Performance Evaluator",
    "decision": "Master Orchestrator",
}


class State(TypedDict, total=False):
    goal: str
    target: dict
    gaps: dict
    duration: int
    focus: str
    reason: str
    session: dict
    answer: str
    evaluation: dict
    next_question: dict
    route: str


class Deadline(Exception):
    pass


class WorkflowFailure(Exception):
    pass


def default_profile(name):
    return {
        "name": name,
        "role": "Backend Developer",
        "education": "",
        "graduation_year": None,
        "skills": [],
        "companies": [],
        "hours": 2,
        "deadline": None,
        "theme": "dark",
        "notifications": True,
        "learning_preference": "balanced",
    }


def new_run(store, owner, goal, demo=False, duration=7):
    run = {
        "id": uid(),
        "goal": goal,
        "status": "queued",
        "mode": "deterministic demo"
        if demo
        else "model enabled"
        if config.LLM_API_KEY
        else "rules based",
        "created_at": now(),
        "duration": duration,
        "checkpoint": [],
        "event_count": 0,
    }
    store.put("agent_runs", owner, run, run["id"])
    return run


class Workflow:
    def __init__(self, store, owner, run, demo=False, budget=35):
        self.store, self.owner, self.run, self.demo = store, owner, run, demo
        self.deadline = time.monotonic() + budget

    def get(self, bucket, key="current"):
        return self.store.get(bucket, self.owner, key)

    def put(self, bucket, data, key="current"):
        self.store.put(bucket, self.owner, data, key)

    def event(self, agent, status, summary, **info):
        self.run["event_count"] += 1
        seq = self.run["event_count"]
        event = {
            "id": f"{self.run['id']}-{seq:03}",
            "run_id": self.run["id"],
            "seq": seq,
            "agent": agent,
            "status": status,
            "summary": summary,
            "created_at": now(),
            **info,
        }
        self.put("agent_events", event, event["id"])
        self.put("agent_runs", self.run, self.run["id"])

    def check_budget(self):
        if time.monotonic() >= self.deadline:
            raise Deadline("The workflow reached its execution deadline.")

    def node(self, name, fn, task):
        def invoke(state):
            start = time.monotonic()
            self.check_budget()
            self.event(LABELS[name], "running", task)
            update, summary = fn(state)
            self.check_budget()
            self.run["checkpoint"].append({"step": name, "at": now()})
            self.event(
                LABELS[name],
                "completed",
                summary,
                duration_ms=round((time.monotonic() - start) * 1000),
            )
            return update

        return invoke

    def tool(self, agent, name, execute, fallback, fallback_summary, recoverable):
        for attempt in (1, 2):
            self.check_budget()
            self.event(agent, "tool", f"Calling {name}", tool=name, attempt=attempt)
            try:
                return execute()
            except recoverable:
                self.event(
                    agent,
                    "retry" if attempt == 1 else "fallback",
                    f"{name} failed. "
                    + ("Retrying once." if attempt == 1 else fallback_summary),
                    tool=name,
                    attempt=attempt,
                )
        return fallback()

    def plan(self, state):
        profile = self.get("student_profiles")
        resume = self.get("resumes")
        if state["goal"] == "answer":
            route = "evaluate"
        elif state["goal"] == "question":
            route = "question"
        elif state["goal"] == "resume" and resume:
            route = "resume"
        elif state["goal"] in {"skills", "roadmap"}:
            route = "skills"
        else:
            route = "resume" if resume else "jobs"
        return {"route": route}, f"Selected {LABELS[route]} for {profile['role']}."

    def resume(self, state):
        document = self.get("resumes")
        self.event(
            LABELS["resume"],
            "tool",
            "Matching resume evidence against role requirements.",
            tool="resume_catalogue",
        )
        target = self.get("jobs") or job_agent.role_target(
            self.get("student_profiles")["role"]
        )
        result = resume_agent.analyze(document["text"], target["required"])
        self.put("resumes", {**document, "result": result})
        return {}, f"Extracted {len(result['skills'])} skill mentions."

    def jobs(self, state):
        profile = self.get("student_profiles")
        chosen = self.get("jobs")
        if chosen:
            target = chosen
        elif config.ADZUNA_APP_ID and config.ADZUNA_APP_KEY and not self.demo:
            import httpx

            listings = self.tool(
                LABELS["jobs"],
                "Adzuna",
                lambda: job_agent.fetch(profile["role"], ""),
                list,
                "Using the role skill catalogue.",
                (httpx.HTTPError, ValueError, KeyError, TypeError),
            )
            resume_skills = (
                (self.get("resumes") or {}).get("result", {}).get("skills", [])
            )
            ranked = job_agent.rank(listings, profile["skills"] + resume_skills)
            target = next(
                (job for job in ranked if job["required"]),
                job_agent.role_target(profile["role"]),
            )
        else:
            self.event(
                LABELS["jobs"],
                "tool",
                "Loaded a role skill catalogue.",
                tool="role_catalogue",
            )
            target = job_agent.role_target(profile["role"])
        self.put("jobs", target)
        doc = self.get("resumes")
        if doc:
            self.put(
                "resumes",
                {
                    **doc,
                    "result": resume_agent.analyze(doc["text"], target["required"]),
                },
            )
        return (
            {"target": target},
            f"Loaded {len(target['required'])} required competencies from {target['source']}.",
        )

    def skills(self, state):
        profile = self.get("student_profiles")
        target = (
            state.get("target")
            or self.get("jobs")
            or job_agent.role_target(profile["role"])
        )
        resume = (self.get("resumes") or {}).get("result")
        summary = skill_gap_agent.compare(
            target, profile, resume, self.get("agent_memory") or {}
        )
        self.put("skills", summary)
        high = sum(item["priority"] == "High" for item in summary["items"])
        return {
            "gaps": summary
        }, f"Identified {high} high-priority skills and recorded their evidence."

    def roadmap(self, state):
        with user_lock(self.owner):
            old = self.get("roadmaps")
            plan = roadmap_agent.build(
                self.get("student_profiles"),
                state["gaps"]["items"],
                old,
                state["duration"],
                state.get("reason", "Generated from the current skill priorities."),
                state.get("focus"),
            )
            if old:
                plan["previous_version_id"] = old["id"]
            if state["goal"] == "answer":
                plan["interview"] = {
                    "session_id": state["session"]["id"],
                    "answer_id": state["evaluation"]["id"],
                    "run_id": self.run["id"],
                    "accuracy_threshold": INTERVIEW_REPLAN_THRESHOLD,
                }
            self.put("roadmap_versions", plan, plan["id"])
            self.put("roadmaps", plan)
        return (
            {},
            f"Published roadmap v{plan['version']} with {len(plan['tasks'])} tasks. "
            + plan["reason"],
        )

    def question(self, state):
        session = state["session"]
        question = interview_agent.question_spec(session, session["topic"])
        if config.LLM_API_KEY and not self.demo:
            previous = (session["answers"] or [{}])[-1]
            model = self.tool(
                LABELS["question"],
                "model.question",
                lambda: llm.structured(
                    "question",
                    {
                        "topic": session["topic"],
                        "kind": session["kind"],
                        "role": session["role"],
                        "company": session["company"],
                        "difficulty": session["difficulty"],
                        "reference_prompt": question["prompt"],
                        "previous_accuracy": previous.get("accuracy"),
                    },
                    interview_agent.QuestionText,
                ),
                lambda: None,
                "Using the question bank.",
                (llm.ModelFailure,),
            )
            if model:
                question.update(prompt=model.prompt, source="Language model")
        return {
            "next_question": question
        }, f"Prepared a {session['difficulty'].lower()} question on {session['topic']}."

    def evaluate(self, state):
        session = state["session"]
        question = session["question"]
        answer = state["answer"]
        result = evaluator_agent.evaluate(question, answer)
        if config.LLM_API_KEY and not self.demo:
            score = self.tool(
                LABELS["evaluate"],
                "model.evaluate",
                lambda: llm.structured(
                    "evaluate",
                    {
                        "question": question["prompt"],
                        "reference_concepts": question["concepts"],
                        "answer": answer,
                    },
                    evaluator_agent.Evaluation,
                ),
                lambda: None,
                "Using deterministic evidence coverage.",
                (llm.ModelFailure,),
            )
            if score:
                result = {**score.model_dump(), "source": "Language model rubric"}
        result.update(
            {
                "id": question["id"],
                "question": question["prompt"],
                "topic": question["topic"],
                "answer": answer,
                "created_at": now(),
            }
        )
        result["score"] = round(sum(result[key] for key in evaluator_agent.METRICS) / 4)
        self.put("interview_answers", result, result["id"])
        session["answers"].append(result)
        interview_agent.adapt(session, result["score"])
        topic = question["topic"]
        memory = self.get("agent_memory") or {"proficiency": {}}
        if topic != "Behavioral":
            prior = memory["proficiency"].get(topic, {"accuracy": 0, "count": 0})
            if prior.get("last_answer") != question["id"]:
                count = prior["count"]
                memory["proficiency"][topic] = {
                    "accuracy": round(
                        (prior["accuracy"] * count + result["accuracy"]) / (count + 1)
                    ),
                    "count": count + 1,
                    "last_answer": question["id"],
                }
        memory["last_feedback"] = result["feedback"]
        memory["weak_topics"] = [
            topic
            for topic, data in memory["proficiency"].items()
            if data["accuracy"] < 55
        ]
        self.put("agent_memory", memory)
        return {
            "evaluation": result,
            "session": session,
        }, f"Recorded {result['score']}% rubric score and updated proficiency evidence."

    def decision(self, state):
        result = state["evaluation"]
        old = self.get("roadmaps")
        topic = result["topic"]
        target = self.get("jobs") or job_agent.role_target(
            self.get("student_profiles")["role"]
        )
        accuracy = result["accuracy"]
        skip_reason = None
        if accuracy >= INTERVIEW_REPLAN_THRESHOLD:
            skip_reason = (
                f"{topic} scored {accuracy}% accuracy, meeting the "
                f"{INTERVIEW_REPLAN_THRESHOLD}% replanning threshold."
            )
        elif topic not in target["required"] + target["preferred"]:
            skip_reason = f"{topic} falls outside the target's required and preferred skills."
        elif old and all(task["complete"] for task in old["tasks"]):
            skip_reason = "The roadmap has no unfinished tasks."
        elif old and topic == old.get("focus"):
            skip_reason = f"{topic} is already the roadmap focus."

        if skip_reason:
            return {"route": "skills"}, f"Skipped roadmap replanning. {skip_reason}"
        return {
            "route": "skills",
            "focus": topic,
            "duration": old["duration"] if old else 7,
            "reason": f"Prioritized {topic} after {accuracy}% interview accuracy.",
        }, f"Triggered replanning for {topic}."

    def graph(self):
        nodes = {
            "plan": ("Choose agents for the current goal.", self.plan),
            "resume": ("Read stored resume evidence.", self.resume),
            "jobs": ("Resolve target job requirements.", self.jobs),
            "skills": ("Compare job requirements with student evidence.", self.skills),
            "roadmap": (
                "Schedule preparation tasks around the student's availability.",
                self.roadmap,
            ),
            "question": ("Generate an adaptive interview question.", self.question),
            "evaluate": (
                "Score the submitted answer against the rubric.",
                self.evaluate,
            ),
            "decision": (
                "Check whether interview evidence requires replanning.",
                self.decision,
            ),
        }
        graph = StateGraph(State)
        for name, (task, func) in nodes.items():
            graph.add_node(name, self.node(name, func, task))
        graph.add_edge(START, "plan")
        graph.add_conditional_edges(
            "plan",
            lambda s: s["route"],
            ["evaluate", "question", "resume", "jobs", "skills"],
        )
        graph.add_conditional_edges(
            "resume", lambda s: END if s["goal"] == "resume" else "jobs", [END, "jobs"]
        )
        graph.add_edge("jobs", "skills")
        graph.add_conditional_edges(
            "skills",
            lambda s: (
                "roadmap"
                if s["goal"] in {"prepare", "roadmap"} or s.get("focus")
                else "question"
                if s["goal"] == "answer" and len(s["session"]["answers"]) < 3
                else END
            ),
            [END, "roadmap", "question"],
        )
        graph.add_conditional_edges(
            "roadmap",
            lambda s: (
                "question"
                if s["goal"] == "answer" and len(s["session"]["answers"]) < 3
                else END
            ),
            [END, "question"],
        )
        graph.add_edge("evaluate", "decision")
        graph.add_edge("decision", "skills")
        graph.add_edge("question", END)
        return graph.compile()

    def execute(self, inputs):
        try:
            self.run["status"] = "running"
            self.event(LABELS["plan"], "running", "Workflow started.")
            result = self.graph().invoke(inputs, {"recursion_limit": 12})
        except Exception as exc:
            self.run["status"] = "failed"
            self.run["finished_at"] = now()
            self.event(
                LABELS["plan"],
                "failed",
                str(exc)
                if isinstance(exc, Deadline)
                else "A workflow step failed. Review the checkpoint and retry.",
            )
            if isinstance(exc, Deadline):
                raise
            raise WorkflowFailure("The workflow failed.") from exc
        self.run["status"] = "completed"
        self.run["finished_at"] = now()
        self.event(LABELS["plan"], "completed", "Workflow completed.")
        return result
