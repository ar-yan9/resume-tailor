"""A curated skill vocabulary.

Matching is literal against this list plus a small set of aliases. It is
deliberately a fixed vocabulary: a keyword is only counted when it is a term we
can name, which keeps the coverage figure explainable.
"""

from __future__ import annotations

import re

# canonical name -> aliases
SKILLS: dict[str, list[str]] = {
    # languages
    "Python": ["python", "python3"],
    "Java": ["java"],
    "JavaScript": ["javascript", "js", "es6"],
    "TypeScript": ["typescript", "ts"],
    "C": ["c language"],
    "C++": ["c++", "cpp"],
    "C#": ["c#", "csharp", ".net c#"],
    "Go": ["golang", "go lang", "Go"],
    "Rust": ["rust"],
    "Ruby": ["ruby"],
    "PHP": ["php"],
    "Swift": ["swift"],
    "Kotlin": ["kotlin"],
    "Dart": ["dart"],
    "R": ["r programming"],
    "SQL": ["sql", "ansi sql"],
    "Bash": ["bash", "shell scripting", "shell script"],
    "PowerShell": ["powershell"],
    # web / frontend
    "HTML": ["html", "html5"],
    "CSS": ["css", "css3"],
    "React": ["react", "react.js", "reactjs"],
    "Next.js": ["next.js", "nextjs"],
    "Vue": ["vue", "vue.js", "vuejs"],
    "Angular": ["angular"],
    "Tailwind CSS": ["tailwind", "tailwindcss"],
    "Vite": ["vite"],
    "Redux": ["redux"],
    "jQuery": ["jquery"],
    "Bootstrap": ["bootstrap"],
    "Sass": ["sass", "scss"],
    "Accessibility": ["a11y", "web accessibility", "wcag"],
    "Responsive design": ["responsive design", "responsive ui", "mobile-first"],
    # backend / api
    "FastAPI": ["fastapi", "fast api"],
    "Flask": ["flask"],
    "Django": ["django"],
    "Node.js": ["node.js", "nodejs", "node"],
    "Express": ["express.js", "expressjs", "express"],
    "NestJS": ["nestjs", "nest.js"],
    "Spring Boot": ["spring boot", "springboot"],
    ".NET": [".net", "dotnet", "asp.net", "asp .net"],
    "REST APIs": ["rest api", "restful", "rest apis", "rest"],
    "GraphQL": ["graphql"],
    "gRPC": ["grpc"],
    "WebSockets": ["websocket", "websockets"],
    "Microservices": ["microservice", "microservices"],
    "Celery": ["celery"],
    "JWT": ["jwt", "json web token"],
    "OAuth": ["oauth", "oauth2", "openid connect"],
    "Webhooks": ["webhook", "webhooks"],
    # data / db
    "PostgreSQL": ["postgresql", "postgres", "psql"],
    "MySQL": ["mysql"],
    "SQLite": ["sqlite", "sqlite3"],
    "MongoDB": ["mongodb", "mongo"],
    "Redis": ["redis"],
    "Elasticsearch": ["elasticsearch", "opensearch"],
    "SQLAlchemy": ["sqlalchemy"],
    "Prisma": ["prisma"],
    "Database design": ["database design", "schema design", "data modelling", "data modeling"],
    "Query optimisation": ["query optimization", "query optimisation", "indexing"],
    "Data modelling": ["etl", "data pipeline", "data pipelines"],
    # data / ml
    "NumPy": ["numpy"],
    "Pandas": ["pandas"],
    "scikit-learn": ["scikit-learn", "sklearn", "scikit learn"],
    "TensorFlow": ["tensorflow"],
    "PyTorch": ["pytorch"],
    "Machine Learning": ["machine learning", "ml models"],
    "AI & ML": ["artificial intelligence", "ai & ml", "ai/ml"],
    "NLP": ["nlp", "natural language processing"],
    "Computer Vision": ["computer vision", "opencv"],
    "Data visualisation": ["data visualization", "data visualisation", "matplotlib", "plotly"],
    "Statistics": ["statistics", "statistical analysis"],
    "Jupyter": ["jupyter", "notebook"],
    # devops / cloud
    "Docker": ["docker"],
    "Kubernetes": ["kubernetes", "k8s"],
    "Docker Compose": ["docker compose", "docker-compose"],
    "Jenkins": ["jenkins"],
    "GitHub Actions": ["github actions", "gh actions"],
    "CI/CD": ["ci/cd", "cicd", "continuous integration", "continuous delivery", "continuous deployment"],
    "Terraform": ["terraform"],
    "Ansible": ["ansible"],
    "Linux": ["linux", "unix"],
    "Nginx": ["nginx"],
    "AWS": ["aws", "amazon web services"],
    "Azure": ["azure", "microsoft azure"],
    "Google Cloud": ["gcp", "google cloud"],
    "Vercel": ["vercel"],
    "Render": ["render.com"],
    "Supabase": ["supabase"],
    "Firebase": ["firebase"],
    "Serverless": ["serverless", "lambda functions"],
    "Monitoring": ["monitoring", "observability", "prometheus", "grafana"],
    "Logging": ["centralized logging", "log aggregation", "structured logging"],
    # security
    "Cybersecurity": ["cybersecurity", "cyber security", "information security", "infosec"],
    "Penetration testing": ["penetration testing", "pentest", "pen testing", "ethical hacking"],
    "Nmap": ["nmap"],
    "Burp Suite": ["burp suite", "burp"],
    "Wireshark": ["wireshark"],
    "SIEM": ["siem", "splunk", "sentinel"],
    "Incident response": ["incident response", "ir playbook"],
    "Threat modelling": ["threat modeling", "threat modelling"],
    "OWASP": ["owasp", "owasp top 10"],
    "Cryptography": ["cryptography", "encryption", "aes", "hashing"],
    "Vulnerability assessment": ["vulnerability assessment", "vulnerability scanning", "nessus"],
    "ISO 27001": ["iso 27001", "iso27001"],
    "GRC": ["grc", "governance risk", "security compliance"],
    "Network security": ["network security", "firewall", "tcp/ip"],
    "Authentication": ["authentication", "authorization", "rbac", "access control"],
    # testing / quality
    "pytest": ["pytest", "py.test"],
    "Jest": ["jest"],
    "Vitest": ["vitest"],
    "Unit testing": ["unit test", "unit tests", "unit testing"],
    "Integration testing": ["integration test", "integration tests", "integration testing"],
    "End-to-end testing": ["end-to-end", "end to end testing", "e2e", "playwright", "cypress"],
    "Test automation": ["test automation", "automated testing"],
    "Code review": ["code review", "code reviews", "peer review"],
    # tools / practice
    "Git": ["git"],
    "GitHub": ["github"],
    "GitLab": ["gitlab"],
    "Jira": ["jira"],
    "Agile": ["agile", "scrum", "kanban", "sprint planning"],
    "Linux administration": ["linux administration", "sysadmin"],
    "Figma": ["figma"],
    "UI/UX": ["ui/ux", "ux design", "ui design", "user experience"],
    "Canva": ["canva"],
    "Data structures": ["data structures", "dsa", "algorithms"],
    "Object-oriented design": ["oop", "object oriented", "object-oriented"],
    "System design": ["system design", "distributed systems", "scalability"],
    "Documentation": ["documentation", "technical writing"],
    "Debugging": ["debugging", "troubleshooting"],
    "Performance optimisation": ["performance optimization", "performance optimisation", "latency"],
    "Caching": ["caching", "cache"],
    "Message queues": ["message queue", "kafka", "rabbitmq"],
    "n8n": ["n8n"],
    "Flutter": ["flutter"],
    "React Native": ["react native"],
    "Android": ["android"],
    "Blazor": ["blazor"],
    "Pandas/NumPy": ["numpy pandas"],
}


def _pattern(alias: str) -> re.Pattern[str]:
    escaped = re.escape(alias).replace(r"\ ", r"\s+")
    flags = 0 if alias == "Go" else re.IGNORECASE
    # "Go" is the language only when written with a capital G; lower-case "go"
    # is a verb and matching it would invent a skill.
    return re.compile(rf"(?<![A-Za-z0-9]){escaped}(?![A-Za-z0-9+#])", flags)


_ALIAS_PATTERNS: list[tuple[str, re.Pattern[str]]] = [
    (canonical, _pattern(alias))
    for canonical, aliases in SKILLS.items()
    for alias in aliases
]


def find_skills(text: str) -> dict[str, int]:
    """Return canonical skills found in text, with how many times each appears."""
    if not text:
        return {}
    found: dict[str, int] = {}
    for canonical, pattern in _ALIAS_PATTERNS:
        count = len(pattern.findall(text))
        if count:
            found[canonical] = max(found.get(canonical, 0), count)
    return found


def canonicalise(term: str) -> str:
    """Map one typed skill onto the vocabulary when possible."""
    cleaned = term.strip().lower()
    if not cleaned:
        return ""
    for canonical, aliases in SKILLS.items():
        if cleaned == canonical.lower() or cleaned in aliases:
            return canonical
    return term.strip()


def skill_list() -> list[str]:
    return sorted(SKILLS)
