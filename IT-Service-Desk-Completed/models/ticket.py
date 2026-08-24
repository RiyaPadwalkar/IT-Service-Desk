from datetime import datetime

from config.database import db


class Ticket(db.Model):
    __tablename__ = "tickets"

    id = db.Column(db.Integer, primary_key=True)
    ticket_number = db.Column(
        db.String(30), unique=True, nullable=False, index=True)
    title = db.Column(db.String(200), nullable=False)
    description = db.Column(db.Text, nullable=False)

    category_id = db.Column(
        db.Integer, db.ForeignKey("ticket_categories.id"), nullable=False
    )

    priority = db.Column(db.String(20), nullable=False,
                         default="medium", index=True)
    severity = db.Column(db.String(20), nullable=False, default="medium")
    status = db.Column(db.String(20), nullable=False,
                       default="open", index=True)

    created_by = db.Column(
        db.Integer, db.ForeignKey("users.id"), nullable=False, index=True
    )
    assigned_to = db.Column(
        db.Integer, db.ForeignKey("users.id"), nullable=True, index=True
    )

    created_at = db.Column(
        db.DateTime, default=datetime.utcnow, nullable=False)
    updated_at = db.Column(
        db.DateTime, default=datetime.utcnow, onupdate=datetime.utcnow, nullable=False
    )
    due_at = db.Column(db.DateTime)
    resolved_at = db.Column(db.DateTime)
    closed_at = db.Column(db.DateTime)
    escalation_level = db.Column(db.Integer, default=0, nullable=False)

    category = db.relationship("TicketCategory", back_populates="tickets")
    creator = db.relationship(
        "User", foreign_keys=[created_by], back_populates="created_tickets"
    )
    assignee = db.relationship(
        "User", foreign_keys=[assigned_to], back_populates="assigned_tickets"
    )

    comments = db.relationship(
        "TicketComment", back_populates="ticket", cascade="all, delete-orphan"
    )
    attachments = db.relationship(
        "TicketAttachment", back_populates="ticket", cascade="all, delete-orphan"
    )
    assignments = db.relationship(
        "TicketAssignment", back_populates="ticket", cascade="all, delete-orphan"
    )
    history = db.relationship(
        "TicketHistory", back_populates="ticket", cascade="all, delete-orphan"
    )
    feedback = db.relationship(
        "Feedback", back_populates="ticket", uselist=False, cascade="all, delete-orphan"
    )

    def get_sla_status(self):
        from datetime import datetime

        if self.status in ("resolved", "closed"):
            return "completed"

        if not self.due_at:
            return "not_available"

        now = datetime.utcnow()

        if now >= self.due_at:
            return "overdue"

        remaining_seconds = (
            self.due_at - now
        ).total_seconds()

        if remaining_seconds <= 4 * 60 * 60:
            return "due_soon"

        return "on_track"

    def to_dict(self):
        return {
            "id": self.id,
            "ticket_number": self.ticket_number,
            "title": self.title,
            "description": self.description,
            "category_id": self.category_id,
            "category": self.category.name if self.category else None,
            "priority": self.priority,
            "severity": self.severity,
            "status": self.status,
            "created_by_id": self.created_by,
            "created_by": self.creator.name if self.creator else None,
            "assigned_to_id": self.assigned_to,
            "assigned_to": self.assignee.name if self.assignee else None,
            "created_at": self.created_at.isoformat() if self.created_at else None,
            "updated_at": self.updated_at.isoformat() if self.updated_at else None,
            "due_at": self.due_at.isoformat() if self.due_at else None,
            "resolved_at": self.resolved_at.isoformat() if self.resolved_at else None,
            "closed_at": self.closed_at.isoformat() if self.closed_at else None,
            "escalation_level": self.escalation_level,
            "sla_status": self.get_sla_status(),
        }
