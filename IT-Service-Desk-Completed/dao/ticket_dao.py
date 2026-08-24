from datetime import datetime
from sqlalchemy import or_, func

from config.database import db
from models.ticket import Ticket
from models.ticket_category import TicketCategory
from models.ticket_assignment import TicketAssignment
from models.ticket_history import TicketHistory
from models.sla_rule import SLARule
from models.user import User


class TicketDAO:
    def get_category_by_id(self, category_id):
        return db.session.get(TicketCategory, category_id)

    def get_active_categories(self):
        return db.session.execute(
            db.select(TicketCategory)
            .where(TicketCategory.is_active.is_(True))
            .order_by(TicketCategory.id)
        ).scalars().all()

    def get_sla_rule(self, priority):
        return db.session.execute(
            db.select(SLARule).where(
                SLARule.priority == priority,
                SLARule.is_active.is_(True),
            )
        ).scalar_one_or_none()

    def get_latest_ticket(self):
        return db.session.execute(
            db.select(Ticket).order_by(Ticket.id.desc()).limit(1)
        ).scalar_one_or_none()

    def create_ticket(self, ticket):
        db.session.add(ticket)
        db.session.flush()
        return ticket

    def get_by_id(self, ticket_id):
        return db.session.get(Ticket, ticket_id)

    def get_ticket_for_user(self, ticket_id, user_id, role):
        query = db.select(Ticket).where(Ticket.id == ticket_id)
        if role == "admin":
            pass
        elif role == "agent":
            query = query.where(Ticket.assigned_to == user_id)
        elif role == "employee":
            query = query.where(Ticket.created_by == user_id)
        else:
            return None
        return db.session.execute(query).scalar_one_or_none()

    def get_overdue_tickets(self):
        return db.session.execute(
            db.select(Ticket).where(
                Ticket.due_at < datetime.utcnow(),
                Ticket.status.notin_(["resolved", "closed"]),
            )
        ).scalars().all()

    def get_user_by_id(self, user_id):
        return db.session.get(User, user_id)

    def deactivate_assignments(self, ticket_id):
        assignments = db.session.execute(
            db.select(TicketAssignment).where(
                TicketAssignment.ticket_id == ticket_id,
                TicketAssignment.is_active.is_(True),
            )
        ).scalars().all()
        for assignment in assignments:
            assignment.is_active = False

    def is_agent_assigned(self, ticket_id, agent_id):
        result = db.session.execute(
            db.select(TicketAssignment).where(
                TicketAssignment.ticket_id == ticket_id,
                TicketAssignment.agent_id == agent_id,
                TicketAssignment.is_active.is_(True),
            )
        ).scalar_one_or_none()
        return result is not None

    def create_assignment(self, assignment):
        db.session.add(assignment)
        return assignment

    def create_history(self, history):
        db.session.add(history)
        return history

    def get_history(self, ticket_id):
        return db.session.execute(
            db.select(TicketHistory)
            .where(TicketHistory.ticket_id == ticket_id)
            .order_by(TicketHistory.created_at.asc(), TicketHistory.id.asc())
        ).scalars().all()

    def get_comments(self, ticket_id):
        from models.ticket_comment import TicketComment
        return db.session.execute(
            db.select(TicketComment)
            .where(TicketComment.ticket_id == ticket_id)
            .order_by(TicketComment.created_at.asc())
        ).scalars().all()

    def get_attachments(self, ticket_id):
        from models.ticket_attachment import TicketAttachment
        return db.session.execute(
            db.select(TicketAttachment)
            .where(TicketAttachment.ticket_id == ticket_id)
            .order_by(TicketAttachment.created_at.desc())
        ).scalars().all()

    def get_attachment_by_id(self, attachment_id):
        from models.ticket_attachment import TicketAttachment
        return db.session.get(TicketAttachment, attachment_id)

    def get_tickets(
        self, user_id, role, status=None, priority=None, category_id=None,
        search=None, page=1, per_page=10
    ):
        query = db.select(Ticket)

        if role == "admin":
            pass
        elif role == "agent":
            query = query.where(Ticket.assigned_to == user_id)
        elif role == "employee":
            query = query.where(Ticket.created_by == user_id)
        else:
            return [], 0

        if status:
            query = query.where(Ticket.status == status)
        if priority:
            query = query.where(Ticket.priority == priority)
        if category_id:
            query = query.where(Ticket.category_id == category_id)
        if search:
            pattern = f"%{search}%"
            query = query.where(or_(
                Ticket.ticket_number.ilike(pattern),
                Ticket.title.ilike(pattern),
                Ticket.description.ilike(pattern),
            ))

        count_query = db.select(func.count()).select_from(query.subquery())
        total = db.session.execute(count_query).scalar_one()

        query = (
            query.order_by(Ticket.created_at.desc(), Ticket.id.desc())
            .offset((page - 1) * per_page)
            .limit(per_page)
        )
        return db.session.execute(query).scalars().all(), total

    def get_comment_by_id(self, comment_id):
        from models.ticket_comment import TicketComment
        return db.session.get(TicketComment, comment_id)

    def create_comment(self, comment):
        db.session.add(comment)
        return comment

    def create_attachment(self, attachment):
        db.session.add(attachment)
        return attachment

    def create_feedback(self, feedback):
        db.session.add(feedback)
        return feedback

    def get_feedback(self, ticket_id):
        from models.feedback import Feedback
        return db.session.execute(
            db.select(Feedback).where(Feedback.ticket_id == ticket_id)
        ).scalar_one_or_none()

    def commit(self):
        db.session.commit()

    def rollback(self):
        db.session.rollback()

    def get_dashboard_statistics(self):
        now = datetime.utcnow()
        total = db.session.execute(db.select(func.count(Ticket.id))).scalar_one()
        open_count = db.session.execute(
            db.select(func.count(Ticket.id)).where(Ticket.status == "open")
        ).scalar_one()
        assigned = db.session.execute(
            db.select(func.count(Ticket.id)).where(Ticket.assigned_to.is_not(None))
        ).scalar_one()
        resolved = db.session.execute(
            db.select(func.count(Ticket.id)).where(Ticket.status == "resolved")
        ).scalar_one()
        closed = db.session.execute(
            db.select(func.count(Ticket.id)).where(Ticket.status == "closed")
        ).scalar_one()
        overdue = db.session.execute(
            db.select(func.count(Ticket.id)).where(
                Ticket.due_at < now,
                Ticket.status.notin_(["resolved", "closed"]),
            )
        ).scalar_one()
        return {
            "total_tickets": total,
            "open_tickets": open_count,
            "assigned_tickets": assigned,
            "resolved_tickets": resolved,
            "closed_tickets": closed,
            "overdue_tickets": overdue,
        }
