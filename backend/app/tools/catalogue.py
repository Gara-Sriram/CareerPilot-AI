import re

ROLE_SKILLS = {
    "Backend Developer": [
        "Python",
        "Node.js",
        "MongoDB",
        "REST APIs",
        "Docker",
        "Redis",
        "System Design",
        "Advanced SQL",
        "CI/CD",
    ],
    "Software Development Engineer": [
        "C++",
        "Python",
        "Data Structures and Algorithms",
        "Git",
        "System Design",
        "Testing",
        "SQL",
    ],
    "Frontend Developer": [
        "JavaScript",
        "TypeScript",
        "React",
        "CSS",
        "Accessibility",
        "Testing",
        "Git",
    ],
    "Full Stack Developer": [
        "React",
        "TypeScript",
        "Node.js",
        "REST APIs",
        "SQL",
        "Docker",
        "Testing",
    ],
    "Data Analyst": [
        "SQL",
        "Advanced SQL",
        "Python",
        "Excel",
        "Power BI",
        "Statistics",
    ],
    "Data Scientist": [
        "Python",
        "SQL",
        "Statistics",
        "Pandas",
        "Machine Learning",
        "Data Visualization",
    ],
    "Machine Learning Engineer": [
        "Python",
        "Machine Learning",
        "PyTorch",
        "Docker",
        "MLOps",
        "Statistics",
    ],
    "DevOps Engineer": [
        "Linux",
        "Docker",
        "Kubernetes",
        "CI/CD",
        "Terraform",
        "Git",
        "AWS",
    ],
    "Cloud Engineer": [
        "AWS",
        "Linux",
        "Networking",
        "Terraform",
        "Docker",
        "Kubernetes",
    ],
    "Embedded Systems Engineer": [
        "C",
        "C++",
        "RTOS",
        "Microcontrollers",
        "UART",
        "I2C",
        "SPI",
    ],
    "Network Engineer": [
        "Networking",
        "TCP/IP",
        "Subnetting",
        "BGP",
        "OSPF",
        "Linux",
        "Python",
    ],
}
ALIASES = {
    "Node.js": ("node.js", "nodejs"),
    "React": ("react", "react.js"),
    "REST APIs": ("rest api", "rest apis", "restful"),
    "Data Structures and Algorithms": (
        "data structures and algorithms",
        "data structures",
        "dsa",
    ),
    "Advanced SQL": (
        "advanced sql",
        "window functions",
        "query optimization",
        "common table expressions",
    ),
    "CI/CD": ("ci/cd", "continuous integration", "github actions"),
    "System Design": ("system design", "distributed systems"),
    "SQL": ("sql", "basic sql", "postgresql", "mysql", "sqlite"),
    "CSS": ("css", "tailwind"),
}
KNOWN = sorted(
    {skill for skills in ROLE_SKILLS.values() for skill in skills} | {"API Design"}
)


def detect(text):
    return [
        skill
        for skill in KNOWN
        if any(
            re.search(
                r"(?<![\w+])" + re.escape(alias) + r"(?![\w+])", text, re.IGNORECASE
            )
            for alias in ALIASES.get(skill, (skill,))
        )
    ]


def normalize(items):
    result = []
    for item in items:
        for skill in detect(item) or [item.strip()]:
            if skill and skill not in result:
                result.append(skill)
    return result
