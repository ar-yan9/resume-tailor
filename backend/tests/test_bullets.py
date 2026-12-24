from app.services.bullets import analyse_bullet, rewrite_bullets


def test_weak_opener_is_replaced():
    result = analyse_bullet("Responsible for building the API")
    assert result["suggestion"].startswith("Owned")
    assert result["starts_with_verb"] is False


def test_missing_number_is_flagged_not_invented():
    result = analyse_bullet("Built the payment API")
    assert result["needs_metric"] is True
    assert not any(char.isdigit() for char in result["suggestion"])


def test_good_bullet_is_left_alone():
    result = analyse_bullet("Reduced API latency by 40% across 3 services")
    assert result["suggestion"] == "Reduced API latency by 40% across 3 services"
    assert result["reasons"] == []


def test_empty_bullets_are_dropped():
    assert rewrite_bullets(["", "  "]) == []
