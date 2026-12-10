from datetime import date, timedelta

from ..core.common import now, uid

EXERCISES = {
    "Advanced SQL": [
        "Write a query using ROW_NUMBER to rank orders within each customer.",
        "Compare GROUP BY with window functions on a small order dataset.",
        "Use EXPLAIN to compare a query with and without an index.",
    ],
    "Docker": [
        "Containerize a small API with a Dockerfile.",
        "Run an API and database together using Docker Compose.",
        "Compare image layers and document how you reduced the build size.",
    ],
    "Redis": [
        "Cache one API response with a TTL.",
        "Simulate an outdated cache entry and implement invalidation.",
        "Compare cache-aside and write-through on the same API.",
    ],
    "System Design": [
        "Sketch a URL-shortener API and estimate read traffic.",
        "Add a database, cache and failure handling to the design.",
        "Explain one latency versus consistency trade-off.",
    ],
    "CI/CD": [
        "Add a workflow that runs unit tests on each push.",
        "Introduce a test failure and verify the build stops.",
        "Add an artifact build after the tests pass.",
    ],
}


def build(profile, gaps, old, duration, reason, focus=None):
    gaps = list(gaps)
    priority = {"High": 0, "Medium": 1, "Low": 2}
    gaps.sort(
        key=lambda item: (
            item["skill"] != focus,
            not item["required"],
            priority[item["priority"]],
        )
    )
    topics = [item["skill"] for item in gaps[:8]] or [profile["role"]]
    today = date.today()
    start = date.fromisoformat(old["start_date"]) if old else today
    completed = [
        dict(task) for task in (old or {}).get("tasks", []) if task["complete"]
    ]
    by_day = {task["day"]: task for task in completed}
    tasks = list(completed)
    completed_dates = {date.fromisoformat(task["date"]) for task in completed}
    next_date = max(start, today)
    planned = 0
    minutes = round(profile["hours"] * 60)
    deadline = (
        date.fromisoformat(profile["deadline"]) if profile.get("deadline") else None
    )
    for day in range(1, duration + 1):
        if day in by_day:
            continue
        planned_date = max(next_date, start + timedelta(days=day - 1))
        while planned_date in completed_dates:
            planned_date += timedelta(days=1)
        if deadline and planned_date > deadline:
            break
        next_date = planned_date + timedelta(days=1)
        topic = (
            focus
            if focus and planned < 3
            else topics[(planned - min(planned, 3) if focus else planned) % len(topics)]
        )
        sequence = sum(task["topic"] == topic for task in tasks)
        choices = EXERCISES.get(
            topic,
            [
                f"Build a small working example that uses {topic}.",
                f"Extend the example and test a common failure in {topic}.",
                f"Explain your {topic} design and solve a timed practice problem.",
            ],
        )
        if profile.get("learning_preference") == "reading":
            objective = (
                f"Review official {topic} documentation and write a short explanation."
            )
        elif profile.get("learning_preference") == "projects":
            objective = f"Add one demonstrable {topic} feature to a portfolio project."
        else:
            objective = (
                f"Explain a core {topic} concept and show it in a working example."
            )
        tasks.append(
            {
                "id": uid(),
                "day": day,
                "date": planned_date.isoformat(),
                "title": f"{topic} · {'practice' if sequence % 3 != 2 else 'assessment'}",
                "topic": topic,
                "objective": objective,
                "exercise": choices[sequence % len(choices)],
                "assessment": "Record your output and explain one decision, one test, and one mistake.",
                "minutes": minutes,
                "difficulty": ["Beginner", "Intermediate", "Intermediate"][
                    sequence % 3
                ],
                "complete": False,
            }
        )
        planned += 1
    tasks.sort(key=lambda task: task["day"])
    return {
        "id": uid(),
        "version": (old or {}).get("version", 0) + 1,
        "duration": duration,
        "start_date": start.isoformat(),
        "created_at": now(),
        "reason": reason,
        "focus": focus,
        "tasks": tasks,
        "milestones": [
            {
                "week": offset // 7 + 1,
                "goal": "Demonstrate progress in "
                + ", ".join(
                    dict.fromkeys(t["topic"] for t in tasks[offset : offset + 7])
                ),
            }
            for offset in range(0, len(tasks), 7)
        ],
    }
