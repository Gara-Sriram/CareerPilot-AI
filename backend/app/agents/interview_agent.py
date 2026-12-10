from pydantic import BaseModel, Field

from ..core.common import uid

DIFFICULTIES = ["Beginner", "Intermediate", "Advanced"]
BANK = {
    "Advanced SQL": [
        (
            "How does GROUP BY differ from a window function? Give an example that ranks orders per customer.",
            [
                ["aggregate", "one row", "collapse"],
                ["retain", "each row", "preserve"],
                ["partition by"],
                ["row_number", "rank(", "dense_rank"],
            ],
        ),
        (
            "Write or describe a query that returns the two newest orders per customer without discarding tied dates unexpectedly.",
            [
                ["partition by", "window function"],
                ["row_number", "rank(", "dense_rank"],
                ["order by", "descending"],
                ["filter", "where", "cte", "subquery"],
            ],
        ),
        (
            "A query filters by customer ID and sorts by order date. What index would you try and how would you measure its impact?",
            [
                ["index"],
                ["composite", "customer_id", "customer id"],
                ["order date", "order_date"],
                ["explain", "query plan", "benchmark"],
            ],
        ),
    ],
    "Data Structures and Algorithms": [
        (
            "How would you find two integers that add to a target in one pass? Explain complexity.",
            [
                ["hash map", "dictionary", "unordered_map", "set"],
                ["complement", "target -", "difference"],
                ["o(n)"],
                ["space", "memory"],
            ],
        ),
        (
            "What changes if you need every distinct pair, including pairs containing duplicates?",
            [
                ["frequency", "counts", "map"],
                ["duplicates", "deduplicate"],
                ["same element", "two occurrences", "index"],
                ["complexity", "o(n"],
            ],
        ),
        (
            "When would you choose breadth-first search, and what structure tracks the frontier?",
            [
                ["queue", "fifo"],
                ["shortest", "minimum"],
                ["unweighted"],
                ["visited", "cycle"],
            ],
        ),
    ],
    "Behavioral": [
        (
            "Tell me about a time a team project was falling behind. How did you respond?",
            [
                ["team", "project"],
                ["responsible", "task", "goal"],
                ["i decided", "i changed", "i asked", "i created"],
                ["result", "improved", "learned", "delivered"],
            ],
        ),
        (
            "Describe a disagreement and how you helped your team choose a direction.",
            [
                ["disagreement", "different", "conflict"],
                ["listen", "feedback", "asked"],
                ["decision", "agreed", "tested"],
                ["result", "learned", "improved"],
            ],
        ),
        (
            "Tell me about a mistake. What did you change, and what evidence showed it worked?",
            [
                ["mistake", "failed", "error"],
                ["changed", "fixed", "learned"],
                ["evidence", "measured", "test"],
                ["result", "improved", "prevented"],
            ],
        ),
    ],
    "Docker": [
        (
            "Explain the difference between a Docker image and a container, and how you would persist the container's data.",
            [
                ["image", "template"],
                ["container", "instance"],
                ["volume", "mount"],
                ["persistent", "restart", "survive"],
            ],
        ),
        (
            "How would you debug a container that works locally but crashes when deployed?",
            [
                ["logs", "stderr"],
                ["environment", "configuration"],
                ["inspect", "image"],
                ["reproduce", "compare", "test"],
            ],
        ),
        (
            "How do multi-stage builds improve a production image?",
            [
                ["stage", "builder"],
                ["copy", "artifact"],
                ["size", "smaller"],
                ["dependencies", "surface"],
            ],
        ),
    ],
}


class QuestionText(BaseModel):
    prompt: str = Field(min_length=12, max_length=700)


def question_spec(session, topic):
    difficulty = DIFFICULTIES.index(session["difficulty"])
    index = max(len(session["answers"]), difficulty)
    if topic in BANK:
        prompt, groups = BANK[topic][index % len(BANK[topic])]
    else:
        prompt = f"Describe how you would use {topic} in a project for a {session['role']} role. Explain one trade-off and how you would test it."
        groups = [
            [topic.lower()],
            ["trade-off", "tradeoff", "limitation", "cost"],
            ["test", "verify", "measure"],
            ["example", "project", "implement"],
        ]
    if session["answers"]:
        prior = session["answers"][-1]
        if prior["accuracy"] < 50:
            if topic == "Advanced SQL" and len(session["answers"]) == 1:
                prompt = "What does PARTITION BY do in a window function? Explain how it could rank orders separately for each customer."
                groups = [
                    ["partition", "group"],
                    ["customer_id", "customer id", "each customer"],
                    ["order by", "sort"],
                    ["row_number", "rank"],
                ]
            else:
                prompt = f"Focus on one concrete example. {prompt}"
    return {
        "id": uid(),
        "prompt": prompt,
        "concepts": groups,
        "topic": topic,
        "difficulty": session["difficulty"],
        "source": "Rubric question bank",
    }


def adapt(session, score):
    index = DIFFICULTIES.index(session["difficulty"])
    change = 1 if score >= 75 else -1 if score < 50 else 0
    session["difficulty"] = DIFFICULTIES[max(0, min(2, index + change))]
