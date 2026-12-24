from app.services.jd_parse import keyword_weight_map, parse_jd


def test_must_and_nice_are_separated(strong_jd):
    analysis = parse_jd(strong_jd)
    must = {item["skill"] for item in analysis["must_have"]}
    nice = {item["skill"] for item in analysis["nice_to_have"]}
    assert "Python" in must
    assert "FastAPI" in must
    assert "Redis" in nice
    assert "Redis" not in must


def test_weights_reflect_buckets(strong_jd):
    weights = keyword_weight_map(parse_jd(strong_jd))
    assert weights["Python"] == 1.0
    assert weights["Redis"] == 0.35


def test_company_and_role_are_guessed(strong_jd):
    analysis = parse_jd(strong_jd)
    assert analysis["company"] == "Acme Systems"
    assert "Backend" in analysis["role_title"]


def test_no_headings_still_finds_skills():
    analysis = parse_jd("We need Python, SQL and Docker for this contract.")
    skills = {item["skill"] for item in analysis["other"]}
    assert {"Python", "SQL", "Docker"} <= skills
    assert analysis["notes"]


def test_empty_description_is_handled():
    analysis = parse_jd("")
    assert analysis["must_have"] == []
    assert analysis["notes"]
