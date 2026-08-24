from flask import (
    Blueprint,
    jsonify,
    request,
    send_file,
)


import os

from flask import current_app

from service.ticket_service import TicketService
from utils.security import current_user, login_required, roles_required


bp = Blueprint("tickets", __name__, url_prefix="/api/tickets")
ticket_service = TicketService()


@bp.post("")
@login_required
def create_ticket():
    data = request.get_json(silent=True)
    if data is None:
        return jsonify({"error": "JSON body is required"}), 400

    try:
        ticket, error = ticket_service.create_ticket(
            data, current_user().id
        )
        if error:
            return jsonify({"error": error}), 400

        return jsonify({
            "message": "Ticket created successfully",
            "ticket": ticket.to_dict(),
        }), 201
    except Exception as error:
        return jsonify({
            "error": "Unable to create ticket",
            "details": str(error),
        }), 500


@bp.get("")
@login_required
def get_tickets():
    status = request.args.get("status")
    priority = request.args.get("priority")
    category_id = request.args.get("category_id", type=int)
    search = request.args.get("search")

    page = request.args.get("page", default=1, type=int)
    per_page = request.args.get("per_page", default=10, type=int)

    if page < 1:
        return jsonify({"error": "Page must be at least 1"}), 400

    if per_page < 1 or per_page > 100:
        return jsonify({
            "error": "per_page must be between 1 and 100"
        }), 400

    user = current_user()

    tickets, total = ticket_service.get_tickets(
        user_id=user.id,
        role=user.role.name,
        status=status,
        priority=priority,
        category_id=category_id,
        search=search,
        page=page,
        per_page=per_page,
    )

    total_pages = (total + per_page - 1) // per_page

    return jsonify({
        "tickets": [ticket.to_dict() for ticket in tickets],
        "pagination": {
            "page": page,
            "per_page": per_page,
            "total_records": total,
            "total_pages": total_pages,
        },
    }), 200


@bp.post("/escalate-overdue")
@login_required
@roles_required("admin")
def escalate_overdue_tickets():
    try:
        admin_user_id = current_user().id

        tickets = ticket_service.escalate_overdue_tickets(
            admin_user_id
        )

        return jsonify({
            "message": "Overdue tickets escalated",
            "count": len(tickets),
            "tickets": [
                {
                    "id": ticket.id,
                    "ticket_number": ticket.ticket_number,
                    "escalation_level": ticket.escalation_level,
                }
                for ticket in tickets
            ],
        }), 200

    except Exception as error:
        return jsonify({
            "error": "Unable to escalate overdue tickets",
            "details": str(error),
        }), 500


@bp.get("/<int:ticket_id>")
@login_required
def get_ticket(ticket_id):
    user = current_user()

    ticket = ticket_service.get_ticket(
        ticket_id=ticket_id,
        user_id=user.id,
        role=user.role.name,
    )

    if not ticket:
        return jsonify({
            "error": "Ticket not found or access denied"
        }), 403

    return jsonify({
        "ticket": ticket.to_dict()
    }), 200


@bp.post("/<int:ticket_id>/assign")
@login_required
@roles_required("admin")
def assign_ticket(ticket_id):
    data = request.get_json(silent=True) or {}
    agent_id = data.get("agent_id")

    if agent_id is None:
        return jsonify({"error": "agent_id is required"}), 400

    if isinstance(agent_id, bool) or not isinstance(agent_id, int):
        return jsonify({"error": "agent_id must be an integer"}), 400

    try:
        ticket, error = ticket_service.assign_ticket(
            ticket_id=ticket_id,
            agent_id=agent_id,
            admin_user_id=current_user().id,
        )

        if error:
            return jsonify({"error": error}), 400

        return jsonify({
            "message": "Ticket assigned",
            "ticket": ticket.to_dict(),
        }), 200
    except Exception as error:
        return jsonify({
            "error": "Unable to assign ticket",
            "details": str(error),
        }), 500


@bp.patch("/<int:ticket_id>/status")
@login_required
@roles_required("agent", "admin")
def change_status(ticket_id):
    data = request.get_json(silent=True) or {}
    new_status = data.get("status")

    if not new_status:
        return jsonify({"error": "status is required"}), 400

    try:
        ticket, error = ticket_service.change_status(
            ticket_id,
            new_status,
            current_user().id,
        )
        if error:
            status_code = 403 if "not authorized" in error.lower() else 400
            return jsonify({"error": error}), status_code

        return jsonify({
            "message": "Ticket status updated",
            "ticket": ticket.to_dict(),
        }), 200
    except Exception as error:
        return jsonify({
            "error": "Unable to update ticket status",
            "details": str(error),
        }), 500


@bp.get("/<int:ticket_id>/history")
@login_required
def history(ticket_id):
    user = current_user()

    ticket = ticket_service.get_ticket(
        ticket_id=ticket_id,
        user_id=user.id,
        role=user.role.name,
    )

    if not ticket:
        return jsonify({
            "error": "Ticket not found or access denied"
        }), 403

    return jsonify({
        "ticket_id": ticket_id,
        "history": [
            item.to_dict()
            for item in ticket_service.get_history(ticket_id)
        ],
    }), 200


@bp.post("/<int:ticket_id>/comments")
@login_required
def add_comment(ticket_id):
    user = current_user()

    ticket = ticket_service.get_ticket(
        ticket_id=ticket_id,
        user_id=user.id,
        role=user.role.name,
    )

    if not ticket:
        return jsonify({
            "error": "Ticket not found or access denied"
        }), 403

    data = request.get_json(silent=True) or {}
    comment = data.get("comment")

    item, error = ticket_service.add_comment(
        ticket_id,
        user.id,
        comment,
    )

    if error:
        return jsonify({"error": error}), 400

    return jsonify({
        "message": "Comment added",
        "comment": {
            "id": item.id,
            "ticket_id": item.ticket_id,
            "user_id": item.user_id,
            "comment": item.comment,
            "created_at": item.created_at.isoformat(),
        },
    }), 201


@bp.get("/<int:ticket_id>/comments")
@login_required
def get_comments(ticket_id):
    user = current_user()

    ticket = ticket_service.get_ticket(
        ticket_id=ticket_id,
        user_id=user.id,
        role=user.role.name,
    )

    if not ticket:
        return jsonify({
            "error": "Ticket not found or access denied"
        }), 403

    items = ticket_service.get_comments(ticket_id)

    return jsonify({
        "comments": [
            {
                "id": x.id,
                "ticket_id": x.ticket_id,
                "user_id": x.user_id,
                "comment": x.comment,
                "created_at": x.created_at.isoformat(),
            }
            for x in items
        ]
    }), 200


@bp.post("/<int:ticket_id>/feedback")
@login_required
def add_feedback(ticket_id):
    user = current_user()

    ticket = ticket_service.get_ticket(
        ticket_id=ticket_id,
        user_id=user.id,
        role=user.role.name,
    )

    if not ticket:
        return jsonify({
            "error": "Ticket not found or access denied"
        }), 403

    data = request.get_json(silent=True) or {}

    rating = data.get("rating")
    comment = data.get("comment")

    item, error = ticket_service.add_feedback(
        ticket_id,
        user.id,
        rating,
        comment,
    )

    if error:
        status_code = 403 if "not authorized" in error.lower() or "only employees" in error.lower() else 400
        return jsonify({"error": error}), status_code

    return jsonify({
        "message": "Feedback submitted",
        "feedback": {
            "id": item.id,
            "ticket_id": item.ticket_id,
            "rating": item.rating,
            "comment": item.comment,
            "created_at": item.created_at.isoformat(),
        },
    }), 201


@bp.post("/<int:ticket_id>/attachments")
@login_required
def upload_attachment(ticket_id):
    if "file" not in request.files:
        return jsonify({
            "error": "File is required"
        }), 400

    file = request.files["file"]

    try:
        attachment, error = (
            ticket_service.upload_attachment(
                ticket_id=ticket_id,
                user_id=current_user().id,
                file=file,
                upload_folder=current_app.config[
                    "UPLOAD_FOLDER"
                ],
            )
        )

        if error:
            if error == "Ticket not found":
                return jsonify({
                    "error": error
                }), 404

            if "not authorized" in error.lower():
                return jsonify({
                    "error": error
                }), 403

            return jsonify({
                "error": error
            }), 400

        return jsonify({
            "message": "Attachment uploaded successfully",
            "attachment": attachment.to_dict(),
        }), 201

    except Exception as error:
        return jsonify({
            "error": "Unable to upload attachment",
            "details": str(error),
        }), 500


@bp.get("/<int:ticket_id>/attachments")
@login_required
def get_attachments(ticket_id):
    allowed, error = ticket_service.can_access_ticket(
        ticket_id,
        current_user().id
    )

    if not allowed:
        status_code = (
            404
            if error == "Ticket not found"
            else 403
        )

        return jsonify({
            "error": error
        }), status_code

    attachments = ticket_service.get_attachments(
        ticket_id
    )

    return jsonify({
        "ticket_id": ticket_id,
        "attachments": [
            attachment.to_dict()
            for attachment in attachments
        ],
    }), 200


@bp.get(
    "/<int:ticket_id>/attachments/<int:attachment_id>/download"
)
@login_required
def download_attachment(
    ticket_id,
    attachment_id
):
    allowed, error = ticket_service.can_access_ticket(
        ticket_id,
        current_user().id
    )

    if not allowed:
        status_code = (
            404
            if error == "Ticket not found"
            else 403
        )

        return jsonify({
            "error": error
        }), status_code

    attachment = ticket_service.get_attachment_by_id(
        attachment_id
    )

    if not attachment:
        return jsonify({
            "error": "Attachment not found"
        }), 404

    if attachment.ticket_id != ticket_id:
        return jsonify({
            "error": "Attachment does not belong to this ticket"
        }), 404

    if not os.path.isfile(
        attachment.file_path
    ):
        return jsonify({
            "error": "Attachment file not found"
        }), 404

    return send_file(
        attachment.file_path,
        as_attachment=True,
        download_name=attachment.original_filename,
        mimetype=attachment.content_type,
    )
