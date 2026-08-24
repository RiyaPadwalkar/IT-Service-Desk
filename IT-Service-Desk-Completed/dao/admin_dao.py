from datetime import datetime
from sqlalchemy import func

from config.database import db
from models.ticket import Ticket
from models.ticket_category import TicketCategory
from models.user import User
from models.role import Role


class AdminDAO:
    def get_total_tickets(self):
        return db.session.execute(
            db.select(func.count(Ticket.id))
        ).scalar_one()

    def get_status_counts(self):
        rows = db.session.execute(
            db.select(Ticket.status, func.count(Ticket.id))
            .group_by(Ticket.status)
        ).all()
        return {status: count for status, count in rows}

    def get_priority_counts(self):
        rows = db.session.execute(
            db.select(Ticket.priority, func.count(Ticket.id))
            .group_by(Ticket.priority)
        ).all()
        return {priority: count for priority, count in rows}

    def get_category_counts(self):
        rows = db.session.execute(
            db.select(TicketCategory.name, func.count(Ticket.id))
            .join(Ticket, Ticket.category_id == TicketCategory.id)
            .group_by(TicketCategory.id, TicketCategory.name)
        ).all()
        return {category: count for category, count in rows}

    def get_overdue_tickets(self):
        return db.session.execute(
            db.select(Ticket)
            .where(
                Ticket.due_at < datetime.utcnow(),
                ~Ticket.status.in_(["resolved", "closed"]),
            )
            .order_by(Ticket.due_at.asc())
        ).scalars().all()

    def get_agent_workload(self):
        rows = db.session.execute(
            db.select(User.id, User.name, func.count(Ticket.id))
            .join(Ticket, Ticket.assigned_to == User.id)
            .join(Role, User.role_id == Role.id)
            .where(Role.name == "agent", User.is_active.is_(True))
            .group_by(User.id, User.name)
            .order_by(func.count(Ticket.id).desc())
        ).all()
        return [
            {"agent_id": agent_id, "agent_name": name, "ticket_count": ticket_count}
            for agent_id, name, ticket_count in rows
        ]

    def get_sla_statistics(self):
        now = datetime.utcnow()
        total = db.session.execute(
            db.select(func.count(Ticket.id))
        ).scalar_one()
        overdue = db.session.execute(
            db.select(func.count(Ticket.id)).where(
                Ticket.due_at < now,
                ~Ticket.status.in_(["resolved", "closed"]),
            )
        ).scalar_one()
        completed = db.session.execute(
            db.select(func.count(Ticket.id)).where(
                Ticket.status.in_(["resolved", "closed"])
            )
        ).scalar_one()
        within_sla = total - overdue
        compliance = round((within_sla / total) * 100, 2) if total else 100.0
        return {
            "total_tickets": total,
            "overdue_tickets": overdue,
            "completed_tickets": completed,
            "within_sla": within_sla,
            "sla_compliance_percentage": compliance,
        }
