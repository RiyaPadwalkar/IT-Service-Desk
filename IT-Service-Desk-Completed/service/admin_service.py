from werkzeug.security import generate_password_hash

from dao.admin_dao import AdminDAO
from config.database import db
from models.role import Role
from models.user import User
from models.ticket_category import TicketCategory
from models.sla_rule import SLARule


class AdminService:
    def __init__(self):
        self.admin_dao = AdminDAO()

    def get_dashboard(self):
        return {
            "total_tickets": self.admin_dao.get_total_tickets(),
            "status_counts": self.admin_dao.get_status_counts(),
            "priority_counts": self.admin_dao.get_priority_counts(),
            "category_counts": self.admin_dao.get_category_counts(),
            "sla": self.admin_dao.get_sla_statistics(),
        }

    def get_ticket_report(self):
        return {
            "total_tickets": self.admin_dao.get_total_tickets(),
            "status_counts": self.admin_dao.get_status_counts(),
            "priority_counts": self.admin_dao.get_priority_counts(),
            "category_counts": self.admin_dao.get_category_counts(),
        }

    def get_sla_report(self):
        return self.admin_dao.get_sla_statistics()

    def get_overdue_report(self):
        tickets = self.admin_dao.get_overdue_tickets()
        return [{
            "id": ticket.id,
            "ticket_number": ticket.ticket_number,
            "title": ticket.title,
            "status": ticket.status,
            "priority": ticket.priority,
            "due_at": ticket.due_at.isoformat() if ticket.due_at else None,
            "escalation_level": ticket.escalation_level,
        } for ticket in tickets]

    def get_agent_report(self):
        return self.admin_dao.get_agent_workload()

    def create_agent(self, name, email, password):
        name = (name or "").strip()
        email = (email or "").strip().lower()
        if not name:
            return None, "Agent name is required"
        if not email:
            return None, "Agent email is required"
        if not password:
            return None, "Agent password is required"
        if db.session.execute(
            db.select(User).where(User.email == email)
        ).scalar_one_or_none():
            return None, "Email already exists"

        role = db.session.execute(
            db.select(Role).where(Role.name == "agent")
        ).scalar_one_or_none()
        if not role:
            return None, "Agent role is not configured"

        user = User(
            name=name,
            email=email,
            password_hash=generate_password_hash(password),
            role_id=role.id,
            is_active=True,
        )
        try:
            db.session.add(user)
            db.session.commit()
            return user, None
        except Exception:
            db.session.rollback()
            raise

    def update_agent(self, agent_id, name=None, email=None):
        agent = db.session.get(User, agent_id)
        if not agent or not agent.role or agent.role.name != "agent":
            return None, "Agent not found"

        if name is not None:
            name = name.strip()
            if not name:
                return None, "Agent name cannot be empty"
            agent.name = name

        if email is not None:
            email = email.strip().lower()
            if not email:
                return None, "Agent email cannot be empty"
            existing = db.session.execute(
                db.select(User).where(User.email == email, User.id != agent_id)
            ).scalar_one_or_none()
            if existing:
                return None, "Email already exists"
            agent.email = email

        try:
            db.session.commit()
            return agent, None
        except Exception:
            db.session.rollback()
            raise

    def set_agent_active(self, agent_id, active):
        agent = db.session.get(User, agent_id)
        if not agent or not agent.role or agent.role.name != "agent":
            return None, "Agent not found"
        agent.is_active = bool(active)
        try:
            db.session.commit()
            return agent, None
        except Exception:
            db.session.rollback()
            raise

    def update_category(self, category_id, name=None, description=None, is_active=None):
        category = db.session.get(TicketCategory, category_id)
        if not category:
            return None, "Category not found"
        if name is not None:
            name = name.strip()
            if not name:
                return None, "Category name is required"
            existing = db.session.execute(
                db.select(TicketCategory).where(
                    TicketCategory.name == name,
                    TicketCategory.id != category_id,
                )
            ).scalar_one_or_none()
            if existing:
                return None, "Category already exists"
            category.name = name
        if description is not None:
            category.description = description.strip()
        if is_active is not None:
            category.is_active = bool(is_active)
        try:
            db.session.commit()
            return category, None
        except Exception:
            db.session.rollback()
            raise

    def create_sla(self, priority, response_hours, resolution_hours):
        priority = (priority or "").strip().lower()
        if priority not in {"low", "medium", "high", "critical"}:
            return None, "Priority must be low, medium, high, or critical"
        try:
            response_hours = int(response_hours)
            resolution_hours = int(resolution_hours)
        except (TypeError, ValueError):
            return None, "SLA hours must be integers"
        if response_hours <= 0 or resolution_hours <= 0:
            return None, "SLA hours must be positive"
        if db.session.execute(
            db.select(SLARule).where(SLARule.priority == priority)
        ).scalar_one_or_none():
            return None, "SLA rule already exists for this priority"

        rule = SLARule(
            priority=priority,
            response_hours=response_hours,
            resolution_hours=resolution_hours,
            is_active=True,
        )
        try:
            db.session.add(rule)
            db.session.commit()
            return rule, None
        except Exception:
            db.session.rollback()
            raise

    def update_sla(self, rule_id, response_hours=None, resolution_hours=None, is_active=None):
        rule = db.session.get(SLARule, rule_id)
        if not rule:
            return None, "SLA rule not found"
        if response_hours is not None:
            try:
                response_hours = int(response_hours)
            except (TypeError, ValueError):
                return None, "Response hours must be an integer"
            if response_hours <= 0:
                return None, "Response hours must be positive"
            rule.response_hours = response_hours
        if resolution_hours is not None:
            try:
                resolution_hours = int(resolution_hours)
            except (TypeError, ValueError):
                return None, "Resolution hours must be an integer"
            if resolution_hours <= 0:
                return None, "Resolution hours must be positive"
            rule.resolution_hours = resolution_hours
        if is_active is not None:
            rule.is_active = bool(is_active)
        try:
            db.session.commit()
            return rule, None
        except Exception:
            db.session.rollback()
            raise

    def get_pending_employee_registrations(self):
        return db.session.execute(
            db.select(User)
            .join(Role)
            .where(
                Role.name == "employee",
                User.approval_status == "pending",
            )
            .order_by(User.created_at.asc(), User.id.asc())
        ).scalars().all()

    def approve_employee(self, user_id):
        user = db.session.get(User, user_id)
        if not user or not user.role or user.role.name != "employee":
            return None, "Employee registration not found"
        if user.approval_status != "pending":
            return None, "Registration is not pending"

        user.approval_status = "approved"
        user.is_active = True
        try:
            db.session.commit()
            return user, None
        except Exception:
            db.session.rollback()
            raise

    def reject_employee(self, user_id):
        user = db.session.get(User, user_id)
        if not user or not user.role or user.role.name != "employee":
            return None, "Employee registration not found"
        if user.approval_status != "pending":
            return None, "Registration is not pending"

        user.approval_status = "rejected"
        user.is_active = False
        try:
            db.session.commit()
            return user, None
        except Exception:
            db.session.rollback()
            raise
