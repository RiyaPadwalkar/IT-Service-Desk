from io import BytesIO
from datetime import datetime, timedelta

from config.database import db
from models.ticket import Ticket
from models.ticket_category import TicketCategory
from models.user import User
from models.role import Role
from models.ticket_assignment import TicketAssignment
from models.ticket_history import TicketHistory


def create_ticket_direct(employee_id, category_id=1, status="open", due_at=None):
    ticket = Ticket(
        ticket_number=f"TEST-{datetime.utcnow().strftime('%H%M%S%f')}",
        title="Test ticket",
        description="A test ticket",
        category_id=category_id,
        priority="medium",
        severity="medium",
        status=status,
        created_by=employee_id,
        due_at=due_at or datetime.utcnow() + timedelta(hours=48),
        escalation_level=0,
    )
    db.session.add(ticket)
    db.session.flush()
    db.session.add(TicketHistory(
        ticket_id=ticket.id, user_id=employee_id,
        action="ticket_created", new_value=status
    ))
    db.session.commit()
    return ticket


def test_authentication_and_validation(client):
    assert client.post("/api/auth/login", json={}).status_code == 400
    assert client.post(
        "/api/auth/login",
        json={"email": "employee@example.com", "password": "wrong"}
    ).status_code == 401
    assert client.post(
        "/api/auth/login",
        json={"email": "employee@example.com", "password": "Employee@123"}
    ).status_code == 200


def test_role_authorization(admin_client, agent_client, employee_client):
    # Admin endpoint must reject agent and employee sessions.
    assert agent_client.get("/api/admin/agents").status_code == 403
    assert employee_client.get("/api/admin/agents").status_code == 403
    assert admin_client.get("/api/admin/agents").status_code == 200


def test_ticket_creation_and_search_pagination(employee_client):
    response = employee_client.post("/api/tickets", json={
        "title": "VPN problem",
        "description": "VPN does not connect",
        "category_id": 3,
        "priority": "high",
        "severity": "high",
    })
    assert response.status_code == 201
    ticket = response.get_json()["ticket"]
    assert ticket["status"] == "open"
    assert ticket["sla_status"] in {"on_track", "due_soon"}

    assert employee_client.post("/api/tickets", json={
        "title": "",
        "description": "x",
        "category_id": 3,
    }).status_code == 400

    result = employee_client.get("/api/tickets?search=VPN&page=1&per_page=1")
    assert result.status_code == 200
    assert result.get_json()["pagination"]["page"] == 1


def test_assignment_and_agent_status_authorization(admin_client, agent_client, employee_client):
    employee = db.session.execute(
        db.select(User).where(User.email == "employee@example.com")
    ).scalar_one()
    agent = db.session.execute(
        db.select(User).where(User.email == "agent@example.com")
    ).scalar_one()
    agent2 = db.session.execute(
        db.select(User).where(User.email == "agent2@example.com")
    ).scalar_one()

    ticket = create_ticket_direct(employee.id)

    assert admin_client.post(
        f"/api/tickets/{ticket.id}/assign", json={"agent_id": agent.id}
    ).status_code == 200

    # Agent A can update own assigned ticket.
    assert agent_client.patch(
        f"/api/tickets/{ticket.id}/status", json={"status": "in_progress"}
    ).status_code == 200

    assert agent_client.patch(
        f"/api/tickets/{ticket.id}/status", json={"status": "closed"}
    ).status_code == 400

    # Agent B cannot update Agent A's ticket.
    agent2_client = employee_client.application.test_client()
    agent2_client.post(
        "/api/auth/login",
        json={"email": "agent2@example.com", "password": "Agent2@123"}
    )
    assert agent2_client.patch(
        f"/api/tickets/{ticket.id}/status", json={"status": "resolved"}
    ).status_code == 403


def test_comments_history_and_ticket_access(client):
    employee = db.session.execute(
        db.select(User).where(User.email == "employee@example.com")
    ).scalar_one()
    ticket = create_ticket_direct(employee.id)

    response = client.post(
        "/api/auth/login",
        json={"email": "employee@example.com", "password": "Employee@123"},
    )
    assert response.status_code == 200

    assert client.post(
        f"/api/tickets/{ticket.id}/comments",
        json={"comment": "Investigating this issue."}
    ).status_code == 201

    assert client.get(f"/api/tickets/{ticket.id}/comments").status_code == 200
    assert client.get(f"/api/tickets/{ticket.id}/history").status_code == 200


def test_attachments_validation_and_authorization(app, client):
    employee = db.session.execute(
        db.select(User).where(User.email == "employee@example.com")
    ).scalar_one()
    ticket = create_ticket_direct(employee.id)

    client.post(
        "/api/auth/login",
        json={"email": "employee@example.com", "password": "Employee@123"}
    )

    response = client.post(
        f"/api/tickets/{ticket.id}/attachments",
        data={"file": (BytesIO(b"hello"), "note.txt")},
        content_type="multipart/form-data",
    )
    assert response.status_code == 201
    attachment_id = response.get_json()["attachment"]["id"]

    empty = client.post(
        f"/api/tickets/{ticket.id}/attachments",
        data={"file": (BytesIO(b""), "empty.txt")},
        content_type="multipart/form-data",
    )
    assert empty.status_code == 400

    bad = client.post(
        f"/api/tickets/{ticket.id}/attachments",
        data={"file": (BytesIO(b"hello"), "malware.exe")},
        content_type="multipart/form-data",
    )
    assert bad.status_code == 400

    assert client.get(
        f"/api/tickets/{ticket.id}/attachments/{attachment_id}/download"
    ).status_code == 200


def test_feedback_rules(client):
    employee = db.session.execute(
        db.select(User).where(User.email == "employee@example.com")
    ).scalar_one()
    agent = db.session.execute(
        db.select(User).where(User.email == "agent@example.com")
    ).scalar_one()

    open_ticket = create_ticket_direct(employee.id, status="open")
    client.post(
        "/api/auth/login",
        json={"email": "employee@example.com", "password": "Employee@123"}
    )
    assert client.post(
        f"/api/tickets/{open_ticket.id}/feedback",
        json={"rating": 5}
    ).status_code == 400

    closed_ticket = create_ticket_direct(employee.id, status="closed")
    db.session.add(TicketAssignment(
        ticket_id=closed_ticket.id,
        agent_id=agent.id,
        assigned_by=agent.id,
        is_active=True,
    ))
    db.session.commit()

    assert client.post(
        f"/api/tickets/{closed_ticket.id}/feedback",
        json={"rating": 0}
    ).status_code == 400
    assert client.post(
        f"/api/tickets/{closed_ticket.id}/feedback",
        json={"rating": 6}
    ).status_code == 400

    assert client.post(
        f"/api/tickets/{closed_ticket.id}/feedback",
        json={"rating": 5, "comment": "Good service"}
    ).status_code == 201

    duplicate = client.post(
        f"/api/tickets/{closed_ticket.id}/feedback",
        json={"rating": 4, "comment": "Again"}
    )
    assert duplicate.status_code == 400

    client.post(
        "/api/auth/login",
        json={"email": "agent@example.com", "password": "Agent@123"}
    )
    assert client.post(
        f"/api/tickets/{closed_ticket.id}/feedback",
        json={"rating": 5}
    ).status_code == 403

def test_escalation_is_not_repeated(admin_client):
    employee = db.session.execute(
        db.select(User).where(User.email == "employee@example.com")
    ).scalar_one()
    overdue = create_ticket_direct(
        employee.id,
        due_at=datetime.utcnow() - timedelta(hours=1)
    )
    first = admin_client.post("/api/tickets/escalate-overdue")
    assert first.status_code == 200
    assert first.get_json()["count"] >= 1

    second = admin_client.post("/api/tickets/escalate-overdue")
    assert second.status_code == 200
    assert all(
        item["id"] != overdue.id
        for item in second.get_json()["tickets"]
    )


def test_admin_reports_and_crud(admin_client):
    response = admin_client.get("/api/admin/reports/tickets")
    assert response.status_code == 200
    assert "by_status" in response.get_json()["report"]

    agent = admin_client.post("/api/admin/agents", json={
        "name": "Created Agent",
        "email": "created-agent@example.com",
        "password": "Created@123",
    })
    assert agent.status_code == 201

    category = admin_client.post("/api/admin/categories", json={
        "name": "Security",
        "description": "Security incidents",
    })
    assert category.status_code == 201

    sla = admin_client.post("/api/admin/sla", json={
        "priority": "critical",
        "response_hours": 1,
        "resolution_hours": 8,
    })
    assert sla.status_code == 400  # seeded rule already exists
