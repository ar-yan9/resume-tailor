from app.services.certificate_parse import parse_certificate_text

COURSERA = """
Coursera
Certificate of Completion
Google IT Automation with Python
This certifies that Aryan Kumar has successfully completed the online course
Google IT Automation with Python, offered through Coursera.
Issued: 12 March 2026
Credential ID: 8FJ2K9QW7L
Verify at https://coursera.org/verify/8FJ2K9QW7L
"""

PUBLICATION = """
IJSRED - International Journal of Scientific Research and Engineering Development
Certificate of Publication
This is to certify that the paper titled "Cost-Efficient Agricultural Drones" by Aryan
has been published in Volume 9 Issue 2, March - April 2026.
Certificate No: IJSRED/2026/0412
"""


def test_coursera_style_certificate():
    parsed = parse_certificate_text(COURSERA)
    assert parsed["issuer"] == "Coursera"
    assert "Google IT Automation" in parsed["title"]
    assert parsed["date"] == "12 March 2026"
    assert parsed["credential_id"] == "8FJ2K9QW7L"
    assert parsed["url"].startswith("https://coursera.org/verify")
    assert parsed["confidence"] == "high"


def test_publication_certificate():
    parsed = parse_certificate_text(PUBLICATION)
    assert "IJSRED" in parsed["issuer"].upper()
    assert parsed["credential_id"]
    assert parsed["date"]


def test_unknown_text_says_so():
    parsed = parse_certificate_text("hello")
    assert parsed["confidence"] == "low"
    assert parsed["warnings"]
