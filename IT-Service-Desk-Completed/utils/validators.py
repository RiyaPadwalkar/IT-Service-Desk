import os

ALLOWED_PRIORITIES = {"low", "medium", "high", "critical"}
ALLOWED_SEVERITIES = {"low", "medium", "high", "critical"}
ALLOWED_STATUSES = {"open", "assigned", "in_progress", "resolved", "closed"}

STATUS_TRANSITIONS = {
    "open": {"assigned"},
    "assigned": {"in_progress"},
    "in_progress": {"resolved"},
    "resolved": {"closed"},
    "closed": set(),
}


def validate_ticket_data(data):
    if not isinstance(data, dict):
        return False, "JSON body is required"

    title = data.get("title")
    description = data.get("description")
    category_id = data.get("category_id")

    if not isinstance(title, str) or not title.strip():
        return False, "Title is required"
    if len(title.strip()) > 200:
        return False, "Title cannot exceed 200 characters"

    if not isinstance(description, str) or not description.strip():
        return False, "Description is required"

    if not isinstance(category_id, int) or category_id < 1:
        return False, "Category ID must be a positive integer"

    priority = data.get("priority", "medium")
    severity = data.get("severity", "medium")

    if priority not in ALLOWED_PRIORITIES:
        return False, "Priority must be low, medium, high, or critical"
    if severity not in ALLOWED_SEVERITIES:
        return False, "Severity must be low, medium, high, or critical"

    return True, None


ALLOWED_ATTACHMENT_EXTENSIONS = {
    "png", "jpg", "jpeg", "pdf", "txt", "log", "csv",
    "doc", "docx", "xls", "xlsx",
}

MAX_ATTACHMENT_SIZE = 5 * 1024 * 1024


def allowed_attachment(filename):
    if not filename or "." not in filename:
        return False
    extension = filename.rsplit(".", 1)[1].lower()
    return extension in ALLOWED_ATTACHMENT_EXTENSIONS


def validate_attachment(file):
    if file is None:
        return False, "File is required"

    if not file.filename:
        return False, "Filename is required"

    if not allowed_attachment(file.filename):
        return False, (
            "Invalid file type. Allowed extensions: "
            "png, jpg, jpeg, pdf, txt, log, csv, doc, docx, xls, xlsx"
        )

    file.seek(0, 2)
    size = file.tell()
    file.seek(0)

    if size == 0:
        return False, "Empty files are not allowed"

    if size > MAX_ATTACHMENT_SIZE:
        return False, "File size must not exceed 5 MB"

    return True, None
