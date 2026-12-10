import re

import pymupdf

from ..tools.catalogue import detect

HEADINGS = {
    "education": r"education|academic background",
    "projects": r"(?:selected |academic |personal )?projects",
    "experience": r"(?:work |professional |internship )?experience|internships",
    "achievements": r"achievements|awards|honors|certifications",
    "skills": r"(?:technical )?skills|technologies",
}


def extract(data):
    if not data.startswith(b"%PDF-"):
        raise ValueError("Choose a valid PDF file.")
    try:
        with pymupdf.open(stream=data, filetype="pdf") as document:
            if document.needs_pass or len(document) > 15:
                raise ValueError("Upload an unlocked PDF with at most 15 pages.")
            text = "\n".join(page.get_text(sort=True)[:16_000] for page in document)[
                :48_000
            ].strip()
    except (RuntimeError, TypeError) as exc:
        raise ValueError("The PDF could not be opened.") from exc
    if not text:
        raise ValueError("This PDF has no searchable text. Export a text-based PDF.")
    return text


def analyze(text, required):
    skills = detect(text)
    headings = {key: "" for key in HEADINGS}
    current = None
    for line in text.splitlines():
        name = line.strip().rstrip(":")
        match = next(
            (
                key
                for key, pattern in HEADINGS.items()
                if re.fullmatch(pattern, name, re.IGNORECASE)
            ),
            None,
        )
        if match:
            current = match
        elif current and name:
            headings[current] = (headings[current] + "\n" + name).strip()[:850]
    absent = [key for key, value in headings.items() if not value]
    missing = [skill for skill in required if skill not in skills]
    matched = len(required) - len(missing)
    return {
        "skills": skills,
        "sections": headings,
        "missing_sections": absent,
        "missing_keywords": missing,
        "score": round(100 * matched / len(required)) if required else None,
        "basis": f"{matched} of {len(required)} required skills appear in the PDF.",
        "strengths": [f"Evidence of {skill}" for skill in required if skill in skills],
        "improvements": [
            f"Add a clear {key} section if you have relevant evidence."
            for key in absent
        ]
        + [f"Add evidence of {skill} after practicing it." for skill in missing],
    }
