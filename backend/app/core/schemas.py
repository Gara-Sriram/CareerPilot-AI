from datetime import date
from typing import Annotated, Literal

from pydantic import BaseModel, Field, StringConstraints

Short = Annotated[
    str, StringConstraints(strip_whitespace=True, min_length=1, max_length=100)
]
Role = Literal[
    "Software Development Engineer",
    "Backend Developer",
    "Frontend Developer",
    "Full Stack Developer",
    "Data Analyst",
    "Data Scientist",
    "Machine Learning Engineer",
    "DevOps Engineer",
    "Cloud Engineer",
    "Embedded Systems Engineer",
    "Network Engineer",
]
Duration = Literal[7, 15, 30, 60, 90]
Stage = Literal["Saved", "Applied", "Assessment", "Interview", "Offer", "Rejected"]


class Login(BaseModel):
    email: str = Field(min_length=3, max_length=254)
    password: str = Field(min_length=8, max_length=72)


class Registration(Login):
    name: Short


class Profile(BaseModel):
    name: Short
    education: str = Field(default="", max_length=200)
    graduation_year: int | None = Field(default=None, ge=1950, le=2100)
    skills: list[Short] = Field(default_factory=list, max_length=60)
    role: Role = "Backend Developer"
    companies: list[Short] = Field(default_factory=list, max_length=20)
    hours: float = Field(default=2, ge=0.5, le=12)
    deadline: date | None = None
    theme: Literal["dark", "light"] = "dark"
    notifications: bool = True
    learning_preference: Literal["balanced", "projects", "reading"] = "balanced"


class JobDescription(BaseModel):
    title: Short
    description: str = Field(min_length=20, max_length=12_000)


class WorkflowRequest(BaseModel):
    duration: Duration = 7
    goal: Literal["prepare", "skills", "roadmap", "resume"] = "prepare"


class TaskUpdate(BaseModel):
    complete: bool


class InterviewStart(BaseModel):
    kind: Literal["Technical", "DSA", "Behavioral", "Role-specific"] = "Technical"
    difficulty: Literal["Beginner", "Intermediate", "Advanced"] = "Beginner"
    company: str = Field(default="", max_length=100)
    role: Role | None = None


class InterviewSession(BaseModel):
    id: Short


class InterviewAnswer(InterviewSession):
    question_id: Short
    answer: str = Field(min_length=1, max_length=6000)


class Application(BaseModel):
    company: Short
    title: Short
    stage: Stage = "Saved"
    notes: str = Field(default="", max_length=2000)
    deadline: date | None = None
    link: str = Field(default="", max_length=2048)


class ApplicationPatch(BaseModel):
    company: Short | None = None
    title: Short | None = None
    stage: Stage | None = None
    notes: str | None = Field(default=None, max_length=2000)
    deadline: date | None = None
    link: str | None = Field(default=None, max_length=2048)
