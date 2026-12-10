import re
from urllib.parse import urlparse

import httpx

from ..core import config
from ..tools.catalogue import ROLE_SKILLS, detect, normalize

SAMPLES = [
    (
        "sample-backend",
        "Backend Developer",
        "Northstar Labs",
        "Bengaluru · Hybrid",
        "Python, Node.js, MongoDB, REST APIs, Docker, Redis, System Design, Advanced SQL, CI/CD",
    ),
    (
        "sample-api",
        "Junior API Engineer",
        "Orbit Systems",
        "Remote",
        "Python, REST APIs, SQL, Docker, Testing",
    ),
    (
        "sample-fullstack",
        "Full Stack Developer",
        "Studio Loop",
        "Hyderabad · Hybrid",
        "React, TypeScript, Node.js, REST APIs, SQL, Docker, Testing",
    ),
    (
        "sample-data",
        "Data Analyst",
        "Meridian Analytics",
        "Mumbai · On-site",
        "SQL, Advanced SQL, Python, Excel, Power BI, Statistics",
    ),
]


def safe_url(value):
    try:
        parts = urlparse(value)
        return (
            value
            if parts.scheme in {"http", "https"}
            and parts.hostname
            and not parts.username
            else ""
        )
    except ValueError:
        return ""


def describe(title, description):
    required, preferred = [], []
    mode = "required"
    for line in description.splitlines():
        chunks = re.split(
            r"(?i)(preferred|nice.to.have|desirable|requirements?|must.have|required|responsibilities)",
            line,
        )
        for index, chunk in enumerate(chunks):
            if index % 2:
                mode = (
                    "preferred"
                    if re.match(
                        "preferred|nice.to.have|desirable", chunk, re.IGNORECASE
                    )
                    else "required"
                )
                continue
            (preferred if mode == "preferred" else required).extend(detect(chunk))
    required = list(dict.fromkeys(required))
    # Advanced SQL and SQL may coexist in a posting as separate requirements.
    experience = re.search(
        r"\b\d+(?:\s*(?:–|-|to)\s*\d+)?\s*\+?\s*years?\b[^.;\n]{0,45}",
        description,
        re.IGNORECASE,
    )
    eligibility = re.search(
        r"[^.;\n]{0,35}\b(?:degree|graduates?|work authorization)\b[^.;\n]{0,55}",
        description,
        re.IGNORECASE,
    )
    return {
        "title": title,
        "description": description,
        "required": required,
        "preferred": sorted(set(preferred) - set(required)),
        "experience": experience.group(0) if experience else "Unspecified",
        "eligibility": eligibility.group(0).strip() if eligibility else "See posting",
        "company": "",
        "location": "",
        "link": "",
        "source": "Pasted description",
    }


def sample_jobs():
    return [
        {
            **describe(title, skills),
            "required": [item.strip() for item in skills.split(",")],
            "id": key,
            "company": company,
            "location": location,
            "experience": "Entry level",
            "eligibility": "Recent graduates",
            "source": "Sample",
        }
        for key, title, company, location, skills in SAMPLES
    ]


def fetch(query, location):
    with httpx.Client(timeout=5, follow_redirects=False) as client:
        response = client.get(
            f"https://api.adzuna.com/v1/api/jobs/{config.ADZUNA_COUNTRY}/search/1",
            params={
                "app_id": config.ADZUNA_APP_ID,
                "app_key": config.ADZUNA_APP_KEY,
                "what": query[:100],
                "where": location[:100],
                "results_per_page": 20,
            },
        )
        response.raise_for_status()
        raw = response.json()
    return [
        {
            **describe(
                str(row.get("title", ""))[:100],
                str(row.get("description", ""))[:12_000],
            ),
            "id": "adzuna-" + str(row["id"]),
            "company": row.get("company", {}).get("display_name", ""),
            "location": row.get("location", {}).get("display_name", ""),
            "link": safe_url(str(row.get("redirect_url", ""))),
            "source": "Adzuna",
        }
        for row in raw["results"][:20]
    ]


def rank(jobs, skills):
    known = set(normalize(skills))
    for job in jobs:
        required = job["required"]
        job["missing"] = [skill for skill in required if skill not in known]
        job["match"] = (
            round(100 * (len(required) - len(job["missing"])) / len(required))
            if required
            else None
        )
    return sorted(
        jobs, key=lambda job: -(job["match"] if job["match"] is not None else -1)
    )


def role_target(role):
    return {
        "title": role,
        "required": ROLE_SKILLS[role],
        "preferred": [],
        "source": "Role skill catalogue",
    }
