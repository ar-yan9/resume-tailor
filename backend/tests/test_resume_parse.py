from app.services.resume_parse import parse_resume

RESUME = """Aryan Kumar
Backend and Security Developer
aryan@example.com | +91 63604 91151 | Bengaluru
https://github.com/ar-yan9 | https://linkedin.com/in/aryan

SUMMARY
Backend developer working in Python and FastAPI.

SKILLS
Python, FastAPI, SQL, Docker, Git, React

EXPERIENCE
Cyber Security Intern — SkillCraft Technologies
Jul 2025 - Aug 2025
- Triaged 120 alerts a week.
- Automated log parsing in Python.

EDUCATION
MCA, Computer Applications — Amity University
2025 - 2027

CERTIFICATIONS
Tata Cybersecurity Analyst Job Simulation, Forage, Jun 2025
"""


def test_contact_block_is_read():
    draft = parse_resume(RESUME)["draft"]
    contact = draft["contact"]
    assert contact["name"] == "Aryan Kumar"
    assert contact["email"] == "aryan@example.com"
    assert "63604" in contact["phone"].replace(" ", "")
    assert contact["location"] == "Bengaluru"
    assert any("github.com" in link["url"] for link in contact["links"])


def test_sections_are_detected():
    draft = parse_resume(RESUME)["draft"]
    assert "Python" in draft["skills"]
    assert draft["experience"][0]["title"] == "Cyber Security Intern"
    assert draft["experience"][0]["org"] == "SkillCraft Technologies"
    assert draft["experience"][0]["start"] == "Jul 2025"
    assert draft["experience"][0]["bullets"][0].startswith("Triaged 120")
    assert draft["education"][0]["degree"].startswith("MCA")
    assert draft["certifications"][0]["issuer"] == "Forage"


def test_empty_input_warns_instead_of_inventing():
    parsed = parse_resume("")
    assert parsed["draft"]["experience"] == []
    assert parsed["warnings"]


def test_education_dates_on_the_next_line():
    text = """Aryan Kumar
aryan@example.com

EDUCATION
MCA, Computer Applications - Amity University
2025 - 2027
"""
    draft = parse_resume(text)["draft"]
    entry = draft["education"][0]
    assert entry["start"] == "2025"
    assert entry["end"] == "2027"


def test_institution_is_not_repeated_in_the_degree():
    text = """Aryan Kumar
aryan@example.com

EDUCATION
MCA, Computer Applications - Amity University
2025 - 2027
"""
    entry = parse_resume(text)["draft"]["education"][0]
    assert entry["degree"] == "MCA, Computer Applications"
    assert entry["org"] == "Amity University"
