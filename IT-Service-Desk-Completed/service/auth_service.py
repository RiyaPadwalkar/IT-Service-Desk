from werkzeug.security import check_password_hash, generate_password_hash

from config.database import db
from dao.user_dao import UserDAO
from models.role import Role
from models.user import User


class AuthService:
    def __init__(self):
        self.user_dao = UserDAO()

    def authenticate(self, email, password):
        user = self.user_dao.get_by_email(email)
        if not user:
            return None
        if getattr(user, "approval_status", "approved") != "approved":
            return None
        if not user.is_active:
            return None
        if not check_password_hash(user.password_hash, password):
            return None
        return user

    def registration_status(self, email):
        user = self.user_dao.get_by_email(email)
        if not user:
            return None
        return getattr(user, "approval_status", "approved")

    def register_employee(self, name, email, password):
        name = (name or "").strip()
        email = (email or "").strip().lower()
        password = password or ""

        if not name:
            return None, "Name is required"
        if not email:
            return None, "Email is required"
        if "@" not in email:
            return None, "Enter a valid email address"
        if len(password) < 8:
            return None, "Password must be at least 8 characters"
        if self.user_dao.get_by_email(email):
            return None, "An account with this email already exists"

        role = db.session.execute(
            db.select(Role).where(Role.name == "employee")
        ).scalar_one_or_none()
        if not role:
            return None, "Employee role is not configured"

        user = User(
            name=name,
            email=email,
            password_hash=generate_password_hash(password),
            role_id=role.id,
            is_active=False,
            approval_status="pending",
        )
        try:
            db.session.add(user)
            db.session.commit()
            return user, None
        except Exception:
            db.session.rollback()
            raise

    def get_user_by_id(self, user_id):
        return self.user_dao.get_by_id(user_id)
