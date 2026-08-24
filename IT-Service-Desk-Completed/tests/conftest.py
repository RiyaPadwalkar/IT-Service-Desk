import os

# Use SQLite for automated tests so the suite does not require a local MySQL server.
os.environ["DATABASE_URL"] = "sqlite:///:memory:"
os.environ["RATELIMIT_ENABLED"] = "false"

import pytest
from werkzeug.security import generate_password_hash

from app import create_app
from config.database import db
from models.role import Role
from models.user import User
from models.ticket_category import TicketCategory
from models.sla_rule import SLARule


@pytest.fixture()
def app():
    application = create_app()
    application.config.update(TESTING=True)
    with application.app_context():
        db.drop_all()
        db.create_all()

        employee_role = Role(name="employee")
        agent_role = Role(name="agent")
        admin_role = Role(name="admin")
        db.session.add_all([employee_role, agent_role, admin_role])
        db.session.flush()

        db.session.add_all([
            User(
                name="Admin User",
                email="admin@example.com",
                password_hash=generate_password_hash("Admin@123"),
                role_id=admin_role.id,
                is_active=True,
            ),
            User(
                name="Support Agent",
                email="agent@example.com",
                password_hash=generate_password_hash("Agent@123"),
                role_id=agent_role.id,
                is_active=True,
            ),
            User(
                name="Second Support Agent",
                email="agent2@example.com",
                password_hash=generate_password_hash("Agent2@123"),
                role_id=agent_role.id,
                is_active=True,
            ),
            User(
                name="Employee User",
                email="employee@example.com",
                password_hash=generate_password_hash("Employee@123"),
                role_id=employee_role.id,
                is_active=True,
            ),
        ])

        db.session.add_all([
            TicketCategory(name="Hardware", description="Hardware", is_active=True),
            TicketCategory(name="Software", description="Software", is_active=True),
            TicketCategory(name="Network", description="Network", is_active=True),
            TicketCategory(name="Access", description="Access", is_active=True),
        ])

        db.session.add_all([
            SLARule(priority="low", response_hours=24, resolution_hours=72, is_active=True),
            SLARule(priority="medium", response_hours=8, resolution_hours=48, is_active=True),
            SLARule(priority="high", response_hours=4, resolution_hours=24, is_active=True),
            SLARule(priority="critical", response_hours=1, resolution_hours=8, is_active=True),
        ])
        db.session.commit()

        yield application
        db.session.remove()
        db.drop_all()


@pytest.fixture()
def client(app):
    return app.test_client()


def login_api(client, email, password):
    response = client.post(
        "/api/auth/login",
        json={"email": email, "password": password},
    )
    assert response.status_code == 200
    return response


@pytest.fixture()
def employee_client(client):
    test_client = client.application.test_client()
    login_api(test_client, "employee@example.com", "Employee@123")
    return test_client


@pytest.fixture()
def agent_client(client):
    test_client = client.application.test_client()
    login_api(test_client, "agent@example.com", "Agent@123")
    return test_client


@pytest.fixture()
def admin_client(client):
    test_client = client.application.test_client()
    login_api(test_client, "admin@example.com", "Admin@123")
    return test_client


@pytest.fixture()
def employee_web_client(client):
    test_client = client.application.test_client()
    response = test_client.post(
        "/login",
        data={"email": "employee@example.com", "password": "Employee@123"},
        follow_redirects=False,
    )
    assert response.status_code == 302
    return test_client


@pytest.fixture()
def agent_web_client(client):
    test_client = client.application.test_client()
    response = test_client.post(
        "/login",
        data={"email": "agent@example.com", "password": "Agent@123"},
        follow_redirects=False,
    )
    assert response.status_code == 302
    return test_client


@pytest.fixture()
def admin_web_client(client):
    test_client = client.application.test_client()
    response = test_client.post(
        "/login",
        data={"email": "admin@example.com", "password": "Admin@123"},
        follow_redirects=False,
    )
    assert response.status_code == 302
    return test_client
