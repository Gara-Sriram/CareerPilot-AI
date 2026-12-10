from ..tools.catalogue import normalize

LEVELS = {
    "missing": 0,
    "unverified": 0,
    "beginner": 35,
    "intermediate": 70,
    "strong": 100,
}


def compare(target, profile, resume, memory):
    declared = set(normalize(profile["skills"]))
    resume_skills = set((resume or {}).get("skills", []))
    records = []
    for skill in dict.fromkeys(target["required"] + target["preferred"]):
        observed = memory.get("proficiency", {}).get(skill)
        required = skill in target["required"]
        if observed:
            score = observed["accuracy"]
            level = (
                "strong"
                if score >= 80
                else "intermediate"
                if score >= 55
                else "beginner"
            )
            evidence = f"Interview technical accuracy {score}% from {observed['count']} answer(s)"
        elif skill in resume_skills or skill in declared:
            level = "unverified"
            evidence = (
                "Mentioned in uploaded PDF"
                if skill in resume_skills
                else "Self-reported in profile"
            )
        elif skill == "Advanced SQL" and "SQL" in (declared | resume_skills):
            level, evidence = (
                "beginner",
                "Basic SQL evidence. Advanced SQL still needs practice.",
            )
        else:
            level, evidence = "missing", "No evidence recorded"
        priority = (
            "High"
            if required and level in {"missing", "beginner"}
            else "Medium"
            if level != "strong"
            else "Low"
        )
        records.append(
            {
                "skill": skill,
                "level": level,
                "value": LEVELS[level],
                "required": required,
                "target": 100 if required else 70,
                "priority": priority,
                "evidence": evidence,
                "hours": {
                    "missing": 8,
                    "beginner": 5,
                    "unverified": 2,
                    "intermediate": 3,
                    "strong": 0,
                }[level],
                "activity": f"Complete a hands-on {skill} exercise and explain your approach.",
            }
        )
    required = [item for item in records if item["required"]]
    return {
        "items": records,
        "readiness": round(sum(item["value"] for item in required) / len(required))
        if required
        else None,
        "basis": "Mean required-skill proficiency. Missing and unverified = 0, beginner = 35, intermediate = 70, strong = 100.",
    }
