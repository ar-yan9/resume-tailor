"""The rubric must be strict, explainable, and reachable by a good resume."""

from app.services.build import build_document
from app.services.jd_parse import parse_jd
from app.services.rubric import MAX_POINTS, THRESHOLD, evaluate


def _score(profile, jd_text="", template="classic"):
    analysis = parse_jd(jd_text)
    document = build_document(profile, analysis)
    return document, evaluate(document, analysis, template)


def test_points_add_up_to_one_hundred():
    assert sum(MAX_POINTS.values()) == 100.0


def test_threshold_is_ninety_five():
    assert THRESHOLD == 95


def test_strong_resume_clears_the_threshold(full_profile, strong_jd):
    document, result = _score(full_profile, strong_jd)
    assert result["score"] >= THRESHOLD, result["breakdown"]
    keys = {item["key"]: item["score"] for item in result["breakdown"]}
    assert keys["contact_block"] == MAX_POINTS["contact_block"]
    assert keys["keyword_coverage"] >= MAX_POINTS["keyword_coverage"] - 0.01
    assert keys["no_stuffing"] == MAX_POINTS["no_stuffing"]


def test_score_equals_sum_of_breakdown(full_profile, strong_jd):
    _, result = _score(full_profile, strong_jd)
    total = sum(item["score"] for item in result["breakdown"])
    assert abs(total - result["score"]) <= 1


def test_missing_contact_fields_cost_points(full_profile, strong_jd):
    broken = {**full_profile, "contact": {**full_profile["contact"], "phone": "", "location": ""}}
    _, result = _score(broken, strong_jd)
    item = next(i for i in result["breakdown"] if i["key"] == "contact_block")
    assert item["score"] == 4.0
    assert any("contact block" in s.lower() for s in result["suggestions"])


def test_missing_keywords_are_listed_and_cost_points(full_profile):
    jd = "Requirements:\n- Python\n- Kubernetes\n- Terraform\n- Go\n"
    _, result = _score(full_profile, jd)
    assert "Kubernetes" in result["missing_keywords"]
    assert "Go" in result["missing_keywords"]
    item = next(i for i in result["breakdown"] if i["key"] == "keyword_coverage")
    assert item["score"] < MAX_POINTS["keyword_coverage"]


def test_no_job_description_scores_zero_coverage(full_profile):
    _, result = _score(full_profile, "")
    item = next(i for i in result["breakdown"] if i["key"] == "keyword_coverage")
    assert item["score"] == 0.0
    assert result["score"] < THRESHOLD


def test_unquantified_bullets_lose_points(full_profile, strong_jd):
    profile = {
        **full_profile,
        "experience": [
            {
                **full_profile["experience"][0],
                "bullets": [
                    "Worked on security alerts.",
                    "Helped the team with documentation.",
                ],
            }
        ],
        "projects": [],
    }
    _, result = _score(profile, strong_jd)
    quantified = next(i for i in result["breakdown"] if i["key"] == "quantified_bullets")
    verbs = next(i for i in result["breakdown"] if i["key"] == "action_verbs")
    assert quantified["score"] == 0.0
    assert verbs["score"] == 0.0


def test_stuffing_is_penalised(full_profile, strong_jd):
    stuffed = {**full_profile, "summary": "Python " * 20 + full_profile["summary"]}
    _, result = _score(stuffed, strong_jd)
    item = next(i for i in result["breakdown"] if i["key"] == "no_stuffing")
    assert item["score"] < MAX_POINTS["no_stuffing"]
    assert result["stuffing"]["flags"]


def test_long_resume_loses_length_points(full_profile, strong_jd):
    profile = {
        **full_profile,
        "summary": full_profile["summary"] + " " + "detail " * 900,
    }
    _, result = _score(profile, strong_jd)
    item = next(i for i in result["breakdown"] if i["key"] == "length")
    assert item["score"] < MAX_POINTS["length"]
