def test_employee_dashboard_and_create_page(employee_web_client):
    assert employee_web_client.get("/employee/dashboard").status_code == 200
    assert employee_web_client.get("/employee/tickets/create").status_code == 200


def test_agent_dashboard_and_admin_dashboard(agent_web_client, admin_web_client):
    assert agent_web_client.get("/agent/dashboard").status_code == 200
    assert admin_web_client.get("/admin/dashboard").status_code == 200
    assert admin_web_client.get("/admin/reports").status_code == 200


def test_frontend_role_restrictions(client):
    assert client.get("/admin/dashboard").status_code in {302, 401}
    assert client.get("/agent/dashboard").status_code in {302, 401}
    assert client.get("/employee/dashboard").status_code in {302, 401}


def test_unauthenticated_api_protection(client):
    assert client.get("/api/tickets").status_code == 401
    assert client.get("/api/admin/agents").status_code == 401


def test_employee_to_admin_to_agent_frontend_flow(
    client, employee_web_client, admin_web_client, agent_web_client
):
    # Employee creates a ticket through the browser.
    response = employee_web_client.post(
        "/employee/tickets/create",
        data={
            "title": "End to end VPN issue",
            "description": "VPN fails during end-to-end test.",
            "category_id": "3",
            "priority": "high",
            "severity": "high",
        },
        follow_redirects=False,
    )
    assert response.status_code == 302

    # Read the created ticket from the database.
    from config.database import db
    from models.ticket import Ticket
    ticket = db.session.execute(
        db.select(Ticket).order_by(Ticket.id.desc())
    ).scalar_one()

    # Admin can open details and assign the ticket.
    assert admin_web_client.get(
        f"/admin/tickets/{ticket.id}"
    ).status_code == 200
    response = admin_web_client.post(
        f"/admin/tickets/{ticket.id}/assign",
        data={"agent_id": "2"},
        follow_redirects=False,
    )
    assert response.status_code == 302

    # Agent can now view the assigned ticket.
    assert agent_web_client.get(
        f"/agent/tickets/{ticket.id}"
    ).status_code == 200


def test_agent_frontend_cannot_open_other_agents_ticket(
    client, admin_client, agent_web_client
):
    from config.database import db
    from models.user import User
    from models.ticket import Ticket

    employee = db.session.execute(
        db.select(User).where(User.email == "employee@example.com")
    ).scalar_one()
    agent2 = db.session.execute(
        db.select(User).where(User.email == "agent2@example.com")
    ).scalar_one()

    ticket = Ticket(
        ticket_number="FRONTEND-UNAUTH-1",
        title="Agent authorization test",
        description="Test",
        category_id=1,
        priority="medium",
        severity="medium",
        status="assigned",
        created_by=employee.id,
        assigned_to=agent2.id,
    )
    db.session.add(ticket)
    db.session.commit()

    response = agent_web_client.get(f"/agent/tickets/{ticket.id}")
    assert response.status_code == 403


def test_employee_registration_frontend_and_admin_approval(client, admin_web_client):
    response = client.post(
        "/register",
        data={
            "name": "Browser Employee",
            "email": "browser-employee@example.com",
            "password": "Browser@123",
            "confirm_password": "Browser@123",
        },
        follow_redirects=False,
    )
    assert response.status_code == 302
    assert "/login" in response.headers["Location"]

    # Admin can review the request in the browser frontend.
    page = admin_web_client.get("/admin/registrations")
    assert page.status_code == 200
    assert b"browser-employee@example.com" in page.data
