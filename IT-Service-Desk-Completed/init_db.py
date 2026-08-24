from werkzeug.security import generate_password_hash
from sqlalchemy import inspect

from app import app
from config.database import db
from models.role import Role
from models.user import User
from models.ticket_category import TicketCategory
from models.sla_rule import SLARule


with app.app_context():
    db.create_all()

    # Existing databases created before employee registration support need this
    # column once. New databases receive it through User.model automatically.
    inspector = inspect(db.engine)
    user_columns = {column["name"] for column in inspector.get_columns("users")}
    if "approval_status" not in user_columns:
        db.session.execute(db.text(
            "ALTER TABLE users ADD COLUMN approval_status VARCHAR(20) "
            "NOT NULL DEFAULT 'approved'"
        ))
        db.session.commit()

    for role_name in ["employee", "agent", "admin"]:
        if not db.session.execute(
            db.select(Role).where(Role.name == role_name)
        ).scalar_one_or_none():
            db.session.add(Role(name=role_name))

    db.session.commit()

    roles = {
        role.name: role
        for role in db.session.execute(db.select(Role)).scalars()
    }

    default_users = [
        ("Admin User", "admin@example.com", "Admin@123", "admin"),
        ("Support Agent", "agent@example.com", "Agent@123", "agent"),
        ("Employee User", "employee@example.com", "Employee@123", "employee"),
    ]

    for name, email, password, role_name in default_users:
        existing = db.session.execute(
            db.select(User).where(User.email == email)
        ).scalar_one_or_none()
        if not existing:
            db.session.add(User(
                name=name,
                email=email,
                password_hash=generate_password_hash(password),
                role_id=roles[role_name].id,
                is_active=True,
                approval_status="approved",
            ))
        elif getattr(existing, "approval_status", None) is None:
            existing.approval_status = "approved"

    categories = [
        ("Hardware", "Laptop, desktop, printer and device issues"),
        ("Software", "Application and operating system issues"),
        ("Network", "Internet, VPN and connectivity issues"),
        ("Access", "Account, password and permission issues"),
    ]

    for name, description in categories:
        if not db.session.execute(
            db.select(TicketCategory).where(TicketCategory.name == name)
        ).scalar_one_or_none():
            db.session.add(TicketCategory(
                name=name,
                description=description,
                is_active=True,
            ))

    sla_rules = [
        ("low", 24, 72),
        ("medium", 8, 48),
        ("high", 4, 24),
        ("critical", 1, 8),
    ]

    for priority, response, resolution in sla_rules:
        if not db.session.execute(
            db.select(SLARule).where(SLARule.priority == priority)
        ).scalar_one_or_none():
            db.session.add(SLARule(
                priority=priority,
                response_hours=response,
                resolution_hours=resolution,
                is_active=True,
            ))

    db.session.commit()

    print("======================================")
    print("DATABASE INITIALIZATION COMPLETE")
    print("Employee registration approval workflow enabled")
    print("JWT authentication enabled")
    print("Admin    : admin@example.com / Admin@123")
    print("Agent    : agent@example.com / Agent@123")
    print("Employee : employee@example.com / Employee@123")
    print("======================================")
