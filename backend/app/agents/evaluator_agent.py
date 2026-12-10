import re

from pydantic import BaseModel, Field

from . import sql_rubric

METRICS = ("accuracy", "completeness", "problem_solving", "communication")


class Evaluation(BaseModel):
    accuracy: int = Field(ge=0, le=100)
    completeness: int = Field(ge=0, le=100)
    problem_solving: int = Field(ge=0, le=100)
    communication: int = Field(ge=0, le=100)
    feedback: str = Field(min_length=4, max_length=1600)
    misconception: str = Field(max_length=800)


def evaluate(question, answer):
    grade = sql_rubric.grade(question, answer)
    if grade is not None:
        return grade

    lower = answer.lower()

    def mentioned(term):
        return re.search(r"(?<!\w)" + re.escape(term) + r"(?!\w)", lower)

    hits = [any(mentioned(term) for term in group) for group in question["concepts"]]
    missing = [
        group[0] for found, group in zip(hits, question["concepts"]) if not found
    ]
    words = len(answer.split())
    accuracy = round(100 * sum(hits) / len(hits))
    return {
        "accuracy": accuracy,
        "completeness": min(100, round(accuracy * 0.8) + min(20, words)),
        "problem_solving": min(
            100, round(accuracy * 0.7) + (30 if words >= 25 and accuracy else 0)
        ),
        "communication": min(100, words * 3),
        "feedback": "Review these expected concepts and explain how they connect: "
        + ", ".join(missing)
        + "."
        if missing
        else "You mentioned all expected concepts. Link them in a concrete example and check edge cases.",
        "misconception": "",
        "source": "Deterministic concept coverage",
    }
