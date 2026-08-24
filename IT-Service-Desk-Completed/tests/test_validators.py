from io import BytesIO

from utils.validators import validate_attachment, validate_ticket_data


def test_ticket_validator():
    ok, error = validate_ticket_data({
        "title": "Title",
        "description": "Description",
        "category_id": 1,
        "priority": "medium",
        "severity": "medium",
    })
    assert ok and error is None

    ok, error = validate_ticket_data({
        "title": "",
        "description": "Description",
        "category_id": 1,
    })
    assert not ok
    assert "Title" in error


def test_attachment_validator():
    ok, error = validate_attachment(
        type("Upload", (), {
            "filename": "test.pdf",
            "seek": lambda self, *args: None,
            "tell": lambda self: 10,
        })()
    )
    assert ok and error is None

    bad = type("Upload", (), {
        "filename": "test.exe",
        "seek": lambda self, *args: None,
        "tell": lambda self: 10,
    })()
    ok, error = validate_attachment(bad)
    assert not ok
    assert "Invalid file type" in error
