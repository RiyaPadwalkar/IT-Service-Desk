# Import all 10 models so SQLAlchemy registers all tables.
from models.role import Role
from models.user import User
from models.ticket_category import TicketCategory
from models.ticket import Ticket
from models.ticket_comment import TicketComment
from models.ticket_attachment import TicketAttachment
from models.ticket_assignment import TicketAssignment
from models.ticket_history import TicketHistory
from models.sla_rule import SLARule
from models.feedback import Feedback

__all__ = [
    "Role",
    "User",
    "TicketCategory",
    "Ticket",
    "TicketComment",
    "TicketAttachment",
    "TicketAssignment",
    "TicketHistory",
    "SLARule",
    "Feedback",
]
