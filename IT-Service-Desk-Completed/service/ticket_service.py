from datetime import datetime, timedelta
import os
import uuid

from werkzeug.utils import secure_filename

from dao.ticket_dao import TicketDAO
from models.ticket import Ticket
from models.ticket_assignment import TicketAssignment
from models.ticket_history import TicketHistory
from utils.validators import STATUS_TRANSITIONS, validate_ticket_data


class TicketService:
    def __init__(self):
        self.ticket_dao = TicketDAO()

    def create_ticket(self, data, user_id):
        valid, error = validate_ticket_data(data)
        if not valid:
            return None, error

        category = self.ticket_dao.get_category_by_id(data["category_id"])
        if not category:
            return None, "Invalid category ID"
        if not category.is_active:
            return None, "Category is inactive"

        priority = data.get("priority", "medium")
        severity = data.get("severity", "medium")
        sla_rule = self.ticket_dao.get_sla_rule(priority)
        if not sla_rule:
            return None, "No active SLA rule found for this priority"

        now = datetime.utcnow()
        latest = self.ticket_dao.get_latest_ticket()
        next_number = (latest.id + 1) if latest else 1
        ticket_number = f"INC-{now.strftime('%Y%m%d')}-{next_number:04d}"
        due_at = now + timedelta(hours=sla_rule.resolution_hours)

        ticket = Ticket(
            ticket_number=ticket_number,
            title=data["title"].strip(),
            description=data["description"].strip(),
            category_id=category.id,
            priority=priority,
            severity=severity,
            status="open",
            created_by=user_id,
            due_at=due_at,
            escalation_level=0,
        )

        try:
            self.ticket_dao.create_ticket(ticket)
            self.ticket_dao.create_history(TicketHistory(
                ticket_id=ticket.id,
                user_id=user_id,
                action="ticket_created",
                old_value=None,
                new_value="open",
            ))
            self.ticket_dao.commit()
            return ticket, None
        except Exception:
            self.ticket_dao.rollback()
            raise

    def get_ticket(self, ticket_id, user_id=None, role=None):
        if user_id is not None and role is not None:
            return self.ticket_dao.get_ticket_for_user(ticket_id, user_id, role)
        return self.ticket_dao.get_by_id(ticket_id)

    def get_tickets(
        self, user_id, role, status=None, priority=None,
        category_id=None, search=None, page=1, per_page=10
    ):
        return self.ticket_dao.get_tickets(
            user_id=user_id, role=role, status=status, priority=priority,
            category_id=category_id, search=search, page=page,
            per_page=per_page,
        )

    def assign_ticket(self, ticket_id, agent_id, admin_user_id):
        ticket = self.ticket_dao.get_by_id(ticket_id)
        if not ticket:
            return None, "Ticket not found"

        agent = self.ticket_dao.get_user_by_id(agent_id)
        if not agent:
            return None, "Agent not found"
        if not agent.role:
            return None, "Selected user has no role"
        if agent.role.name != "agent":
            return None, "Selected user is not a support agent"
        if not agent.is_active:
            return None, "Agent account is inactive"

        try:
            self.ticket_dao.deactivate_assignments(ticket_id)
            assignment = TicketAssignment(
                ticket_id=ticket_id,
                agent_id=agent_id,
                assigned_by=admin_user_id,
                is_active=True,
            )

            old_status = ticket.status
            ticket.assigned_to = agent_id
            ticket.status = "assigned"

            self.ticket_dao.create_assignment(assignment)
            self.ticket_dao.create_history(TicketHistory(
                ticket_id=ticket.id,
                user_id=admin_user_id,
                action="ticket_assigned",
                old_value=old_status,
                new_value=f"assigned_to:{agent_id}",
            ))
            self.ticket_dao.commit()
            return ticket, None
        except Exception:
            self.ticket_dao.rollback()
            raise

    def change_status(self, ticket_id, new_status, user_id):
        ticket = self.ticket_dao.get_by_id(ticket_id)
        if not ticket:
            return None, "Ticket not found"

        user = self.ticket_dao.get_user_by_id(user_id)
        if not user or not user.role:
            return None, "User not found"

        role = user.role.name
        if role == "agent" and not self.ticket_dao.is_agent_assigned(ticket_id, user_id):
            return None, "You are not authorized to update this ticket"
        if role not in {"agent", "admin"}:
            return None, "You are not authorized to update ticket status"

        if new_status not in STATUS_TRANSITIONS:
            return None, "Invalid status"

        allowed = STATUS_TRANSITIONS[ticket.status]
        if new_status not in allowed:
            return None, f"Invalid status transition: {ticket.status} -> {new_status}"

        now = datetime.utcnow()
        old_status = ticket.status
        ticket.status = new_status

        if new_status == "resolved":
            ticket.resolved_at = now
        elif new_status == "closed":
            ticket.closed_at = now

        try:
            self.ticket_dao.create_history(TicketHistory(
                ticket_id=ticket_id,
                user_id=user_id,
                action="status_changed",
                old_value=old_status,
                new_value=new_status,
            ))
            self.ticket_dao.commit()
            return ticket, None
        except Exception:
            self.ticket_dao.rollback()
            raise

    def get_history(self, ticket_id):
        return self.ticket_dao.get_history(ticket_id)

    def add_comment(self, ticket_id, user_id, text):
        from models.ticket_comment import TicketComment
        if not self.get_ticket(ticket_id):
            return None, "Ticket not found"
        if not isinstance(text, str) or not text.strip():
            return None, "Comment is required"

        comment = TicketComment(
            ticket_id=ticket_id, user_id=user_id, comment=text.strip()
        )
        try:
            self.ticket_dao.create_comment(comment)
            self.ticket_dao.create_history(TicketHistory(
                ticket_id=ticket_id,
                user_id=user_id,
                action="comment_added",
                old_value=None,
                new_value=text.strip()[:255],
            ))
            self.ticket_dao.commit()
            return comment, None
        except Exception:
            self.ticket_dao.rollback()
            raise

    def get_comments(self, ticket_id):
        return self.ticket_dao.get_comments(ticket_id)

    def add_feedback(self, ticket_id, user_id, rating, comment):
        from models.feedback import Feedback
        ticket = self.get_ticket(ticket_id)
        if not ticket:
            return None, "Ticket not found"

        user = self.ticket_dao.get_user_by_id(user_id)
        if not user or not user.role:
            return None, "User not found"
        if user.role.name != "employee":
            return None, "Only employees can submit ticket feedback"
        if ticket.created_by != user_id:
            return None, "You are not authorized to submit feedback for this ticket"
        if ticket.status != "closed":
            return None, "Feedback can be submitted only after ticket is closed"
        if isinstance(rating, bool) or not isinstance(rating, int) or not 1 <= rating <= 5:
            return None, "Rating must be between 1 and 5"
        if self.ticket_dao.get_feedback(ticket_id):
            return None, "Feedback already submitted"

        feedback = Feedback(
            ticket_id=ticket_id,
            user_id=user_id,
            rating=rating,
            comment=comment.strip() if isinstance(comment, str) else None,
        )
        try:
            self.ticket_dao.create_feedback(feedback)
            self.ticket_dao.create_history(TicketHistory(
                ticket_id=ticket_id,
                user_id=user_id,
                action="feedback_submitted",
                old_value=None,
                new_value=str(rating),
            ))
            self.ticket_dao.commit()
            return feedback, None
        except Exception:
            self.ticket_dao.rollback()
            raise

    def escalate_overdue_tickets(self, admin_user_id):
        overdue_tickets = self.ticket_dao.get_overdue_tickets()
        escalated = []

        for ticket in overdue_tickets:
            old_level = ticket.escalation_level or 0
            if old_level >= 1:
                continue
            ticket.escalation_level = 1
            self.ticket_dao.create_history(TicketHistory(
                ticket_id=ticket.id,
                user_id=admin_user_id,
                action="ticket_escalated",
                old_value=str(old_level),
                new_value="1",
            ))
            escalated.append(ticket)

        try:
            self.ticket_dao.commit()
            return escalated
        except Exception:
            self.ticket_dao.rollback()
            raise

    def get_dashboard_statistics(self):
        return self.ticket_dao.get_dashboard_statistics()

    def upload_attachment(self, ticket_id, user_id, file, upload_folder):
        from models.ticket_attachment import TicketAttachment
        from utils.validators import validate_attachment

        ticket = self.ticket_dao.get_by_id(ticket_id)
        if not ticket:
            return None, "Ticket not found"

        valid, error = validate_attachment(file)
        if not valid:
            return None, error

        user = self.ticket_dao.get_user_by_id(user_id)
        if not user or not user.role:
            return None, "User not found"

        role_name = user.role.name
        if role_name == "employee" and ticket.created_by != user_id:
            return None, "You are not authorized to upload to this ticket"
        if role_name == "agent" and not self.ticket_dao.is_agent_assigned(ticket_id, user_id):
            return None, "You are not authorized to upload to this ticket"
        if role_name not in {"employee", "agent", "admin"}:
            return None, "Unauthorized"

        os.makedirs(upload_folder, exist_ok=True)
        original_filename = secure_filename(file.filename)
        extension = ""
        if "." in original_filename:
            extension = "." + original_filename.rsplit(".", 1)[1].lower()

        stored_filename = f"{uuid.uuid4().hex}{extension}"
        full_path = os.path.join(upload_folder, stored_filename)
        file.save(full_path)
        file_size = os.path.getsize(full_path)

        attachment = TicketAttachment(
            ticket_id=ticket_id,
            uploaded_by=user_id,
            original_filename=original_filename,
            stored_filename=stored_filename,
            file_path=full_path,
            content_type=file.content_type,
            file_size=file_size,
        )

        try:
            self.ticket_dao.create_attachment(attachment)
            self.ticket_dao.create_history(TicketHistory(
                ticket_id=ticket_id,
                user_id=user_id,
                action="attachment_uploaded",
                old_value=None,
                new_value=original_filename[:255],
            ))
            self.ticket_dao.commit()
            return attachment, None
        except Exception:
            self.ticket_dao.rollback()
            if os.path.exists(full_path):
                os.remove(full_path)
            raise

    def get_attachments(self, ticket_id):
        return self.ticket_dao.get_attachments(ticket_id)

    def get_attachment_by_id(self, attachment_id):
        return self.ticket_dao.get_attachment_by_id(attachment_id)

    def can_access_ticket(self, ticket_id, user_id):
        ticket = self.ticket_dao.get_by_id(ticket_id)
        if not ticket:
            return False, "Ticket not found"

        user = self.ticket_dao.get_user_by_id(user_id)
        if not user or not user.role:
            return False, "User not found"

        role_name = user.role.name
        if role_name == "admin":
            return True, None
        if role_name == "employee" and ticket.created_by == user_id:
            return True, None
        if role_name == "agent" and self.ticket_dao.is_agent_assigned(ticket_id, user_id):
            return True, None

        return False, "You are not authorized to access this ticket"
