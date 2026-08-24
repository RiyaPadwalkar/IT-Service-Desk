from flask import (
    Blueprint, render_template, request, redirect, url_for, current_app
)

from config.database import db
from models.user import User
from models.ticket_category import TicketCategory
from models.ticket import Ticket
from models.role import Role
from models.sla_rule import SLARule
from service.auth_service import AuthService
from service.ticket_service import TicketService
from service.admin_service import AdminService
from utils.security import current_user, create_access_token, set_auth_cookie, clear_auth_cookie

frontend_bp = Blueprint("frontend", __name__)
auth_service = AuthService()
ticket_service = TicketService()
admin_service = AdminService()


def _require_role(role):
    user = current_user()
    return bool(
        user
        and user.is_active
        and user.role
        and user.role.name == role
    )


def _admin_agents():
    return db.session.execute(
        db.select(User).join(User.role)
        .where(User.role.has(name="agent"))
        .order_by(User.name)
    ).scalars().all()


def _active_agents():
    return db.session.execute(
        db.select(User).join(User.role)
        .where(User.is_active.is_(True), User.role.has(name="agent"))
        .order_by(User.name)
    ).scalars().all()


def _active_categories():
    return db.session.execute(
        db.select(TicketCategory)
        .where(TicketCategory.is_active.is_(True))
        .order_by(TicketCategory.name)
    ).scalars().all()


@frontend_bp.get("/login")
def login_page():
    return render_template("login.html")


@frontend_bp.get("/register")
def register_page():
    if current_user():
        return redirect(url_for("frontend.dashboard"))
    return render_template("register.html")


@frontend_bp.post("/register")
def register():
    if current_user():
        return redirect(url_for("frontend.dashboard"))

    password = request.form.get("password", "")
    confirm_password = request.form.get("confirm_password", "")
    if password != confirm_password:
        return render_template("register.html", error="Passwords do not match")

    user, error = auth_service.register_employee(
        request.form.get("name"),
        request.form.get("email"),
        password,
    )
    if error:
        return render_template("register.html", error=error)

    return redirect(url_for(
        "frontend.login_page",
        message="Registration submitted successfully. Wait for admin approval before logging in.",
    ))


@frontend_bp.post("/login")
def login():
    email = request.form.get("email", "").strip().lower()
    password = request.form.get("password", "")

    if not email or not password:
        return render_template("login.html", error="Email and password are required")

    status = auth_service.registration_status(email)
    if status == "pending":
        return render_template("login.html", error="Registration is pending admin approval")
    if status == "rejected":
        return render_template("login.html", error="Registration was rejected by an administrator")

    user = auth_service.authenticate(email, password)
    if not user:
        return render_template("login.html", error="Invalid email or password")
    if not user.is_active:
        return render_template("login.html", error="Account is inactive")

    token = create_access_token(user)
    if user.role.name == "admin":
        target = "frontend.admin_dashboard"
    elif user.role.name == "agent":
        target = "frontend.agent_dashboard"
    else:
        target = "frontend.employee_dashboard"

    response = redirect(url_for(target))
    set_auth_cookie(response, token)
    return response


@frontend_bp.get("/logout")
def logout():
    response = redirect(url_for("frontend.login_page"))
    clear_auth_cookie(response)
    return response


@frontend_bp.get("/dashboard")
def dashboard():
    user = current_user()
    if not user:
        return redirect(url_for("frontend.login_page"))
    if user.role.name == "admin":
        return redirect(url_for("frontend.admin_dashboard"))
    if user.role.name == "agent":
        return redirect(url_for("frontend.agent_dashboard"))
    return redirect(url_for("frontend.employee_dashboard"))


# -------------------- ADMIN --------------------

@frontend_bp.get("/admin/dashboard")
def admin_dashboard():
    if not _require_role("admin"):
        return redirect(url_for("frontend.login_page"))
    statistics = ticket_service.get_dashboard_statistics()
    return render_template("admin/dashboard.html", statistics=statistics)


@frontend_bp.get("/admin/tickets")
def admin_tickets():
    if not _require_role("admin"):
        return redirect(url_for("frontend.login_page"))

    page = max(request.args.get("page", 1, type=int), 1)
    per_page = min(max(request.args.get("per_page", 10, type=int), 1), 100)

    filters = {
        "status": request.args.get("status") or None,
        "priority": request.args.get("priority") or None,
        "category_id": request.args.get("category_id", type=int),
        "search": request.args.get("search", "").strip() or None,
    }

    tickets, total = ticket_service.get_tickets(
        user_id=current_user().id, role="admin",
        page=page, per_page=per_page, **filters
    )
    total_pages = (total + per_page - 1) // per_page

    return render_template(
        "admin/tickets.html",
        tickets=tickets, page=page, per_page=per_page,
        total=total, total_pages=total_pages,
        categories=db.session.execute(
            db.select(TicketCategory).order_by(TicketCategory.name)
        ).scalars().all(),
        filters=filters,
    )


@frontend_bp.get("/admin/tickets/<int:ticket_id>")
def admin_ticket_details(ticket_id):
    if not _require_role("admin"):
        return redirect(url_for("frontend.login_page"))

    ticket = ticket_service.get_ticket(ticket_id)
    if not ticket:
        return "Ticket not found", 404

    return render_template(
        "admin/ticket_details.html",
        ticket=ticket,
        agents=_active_agents(),
        attachments=ticket_service.get_attachments(ticket_id),
        comments=ticket_service.get_comments(ticket_id),
        history=ticket_service.get_history(ticket_id),
    )


@frontend_bp.post("/admin/tickets/<int:ticket_id>/assign")
def assign_ticket(ticket_id):
    if not _require_role("admin"):
        return redirect(url_for("frontend.login_page"))

    agent_id = request.form.get("agent_id", type=int)
    ticket = ticket_service.get_ticket(ticket_id)
    if not ticket:
        return "Ticket not found", 404
    if not agent_id:
        return render_template(
            "admin/ticket_details.html",
            ticket=ticket, agents=_active_agents(),
            attachments=ticket_service.get_attachments(ticket_id),
            comments=ticket_service.get_comments(ticket_id),
            history=ticket_service.get_history(ticket_id),
            error="Please select a support agent.",
        )

    try:
        ticket, error = ticket_service.assign_ticket(
            ticket_id=ticket_id,
            agent_id=agent_id,
            admin_user_id=current_user().id,
        )
        if error:
            return render_template(
                "admin/ticket_details.html",
                ticket=ticket_service.get_ticket(ticket_id),
                agents=_active_agents(),
                attachments=ticket_service.get_attachments(ticket_id),
                comments=ticket_service.get_comments(ticket_id),
                history=ticket_service.get_history(ticket_id),
                error=error,
            )
        return redirect(url_for("frontend.admin_ticket_details", ticket_id=ticket_id))
    except Exception as error:
        return render_template(
            "admin/ticket_details.html",
            ticket=ticket_service.get_ticket(ticket_id),
            agents=_active_agents(),
            attachments=ticket_service.get_attachments(ticket_id),
            comments=ticket_service.get_comments(ticket_id),
            history=ticket_service.get_history(ticket_id),
            error=f"Unable to assign ticket: {error}",
        )


@frontend_bp.post("/admin/tickets/escalate-overdue")
def admin_escalate_overdue():
    if not _require_role("admin"):
        return redirect(url_for("frontend.login_page"))
    try:
        tickets = ticket_service.escalate_overdue_tickets(current_user().id)
        return redirect(url_for("frontend.admin_dashboard", message=f"Overdue tickets escalated: {len(tickets)}"))
    except Exception as error:
        db.session.rollback()
        return redirect(url_for("frontend.admin_dashboard", message=f"Unable to escalate overdue tickets: {error}"))
    return redirect(url_for("frontend.admin_dashboard"))


@frontend_bp.get("/admin/registrations")
def admin_registrations():
    if not _require_role("admin"):
        return redirect(url_for("frontend.login_page"))
    registrations = admin_service.get_pending_employee_registrations()
    return render_template("admin/registrations.html", registrations=registrations)


@frontend_bp.post("/admin/registrations/<int:user_id>/approve")
def admin_approve_registration(user_id):
    if not _require_role("admin"):
        return redirect(url_for("frontend.login_page"))
    user, error = admin_service.approve_employee(user_id)
    if error:
        return redirect(url_for("frontend.admin_registrations", message=error))
    return redirect(url_for(
        "frontend.admin_registrations",
        message=f"Employee registration approved for {user.email}."
    ))


@frontend_bp.post("/admin/registrations/<int:user_id>/reject")
def admin_reject_registration(user_id):
    if not _require_role("admin"):
        return redirect(url_for("frontend.login_page"))
    user, error = admin_service.reject_employee(user_id)
    if error:
        return redirect(url_for("frontend.admin_registrations", message=error))
    return redirect(url_for(
        "frontend.admin_registrations",
        message=f"Employee registration rejected for {user.email}."
    ))


@frontend_bp.get("/admin/agents")
def admin_agents():
    if not _require_role("admin"):
        return redirect(url_for("frontend.login_page"))
    return render_template("admin/agents.html", agents=_admin_agents())


@frontend_bp.post("/admin/agents/create")
def admin_create_agent():
    if not _require_role("admin"):
        return redirect(url_for("frontend.login_page"))
    agent, error = admin_service.create_agent(
        request.form.get("name"), request.form.get("email"),
        request.form.get("password")
    )
    if error:
        return render_template("admin/agents.html", agents=_admin_agents(), error=error)
    return redirect(url_for("frontend.admin_agents", message="Support agent created successfully."))


@frontend_bp.post("/admin/agents/<int:agent_id>/edit")
def admin_edit_agent(agent_id):
    if not _require_role("admin"):
        return redirect(url_for("frontend.login_page"))
    agent, error = admin_service.update_agent(
        agent_id, request.form.get("name"), request.form.get("email")
    )
    if error:
        return redirect(url_for("frontend.admin_agents", message=error))
    return redirect(url_for("frontend.admin_agents", message="Support agent updated successfully."))


@frontend_bp.post("/admin/agents/<int:agent_id>/status")
def admin_toggle_agent(agent_id):
    if not _require_role("admin"):
        return redirect(url_for("frontend.login_page"))
    active = request.form.get("is_active") == "true"
    agent, error = admin_service.set_agent_active(agent_id, active)
    return redirect(url_for("frontend.admin_agents", message=error or ("Agent activated." if active else "Agent deactivated.")))


@frontend_bp.get("/admin/categories")
def admin_categories():
    if not _require_role("admin"):
        return redirect(url_for("frontend.login_page"))
    categories = db.session.execute(
        db.select(TicketCategory).order_by(TicketCategory.id)
    ).scalars().all()
    return render_template("admin/categories.html", categories=categories)


@frontend_bp.post("/admin/categories")
def admin_create_category():
    if not _require_role("admin"):
        return redirect(url_for("frontend.login_page"))
    name = request.form.get("name", "").strip()
    description = request.form.get("description", "").strip()
    if not name:
        return render_template(
            "admin/categories.html",
            categories=db.session.execute(db.select(TicketCategory).order_by(TicketCategory.id)).scalars().all(),
            error="Category name is required",
        )
    if db.session.execute(
        db.select(TicketCategory).where(TicketCategory.name == name)
    ).scalar_one_or_none():
        return render_template(
            "admin/categories.html",
            categories=db.session.execute(db.select(TicketCategory).order_by(TicketCategory.id)).scalars().all(),
            error="Category already exists",
        )
    db.session.add(TicketCategory(name=name, description=description, is_active=True))
    db.session.commit()
    return redirect(url_for("frontend.admin_categories", message="Category created successfully."))


@frontend_bp.post("/admin/categories/<int:category_id>/edit")
def admin_edit_category(category_id):
    if not _require_role("admin"):
        return redirect(url_for("frontend.login_page"))
    category, error = admin_service.update_category(
        category_id,
        request.form.get("name"),
        request.form.get("description"),
        None,
    )
    return redirect(url_for("frontend.admin_categories", message=error or "Category updated successfully."))


@frontend_bp.post("/admin/categories/<int:category_id>/status")
def admin_toggle_category(category_id):
    if not _require_role("admin"):
        return redirect(url_for("frontend.login_page"))
    active = request.form.get("is_active") == "true"
    category, error = admin_service.update_category(
        category_id, None, None, active
    )
    return redirect(url_for("frontend.admin_categories", message=error or ("Category activated." if active else "Category deactivated.")))


@frontend_bp.get("/admin/sla")
def admin_sla():
    if not _require_role("admin"):
        return redirect(url_for("frontend.login_page"))
    rules = db.session.execute(db.select(SLARule).order_by(SLARule.id)).scalars().all()
    return render_template("admin/sla.html", rules=rules)


@frontend_bp.post("/admin/sla/create")
def admin_create_sla():
    if not _require_role("admin"):
        return redirect(url_for("frontend.login_page"))
    rule, error = admin_service.create_sla(
        request.form.get("priority"),
        request.form.get("response_hours"),
        request.form.get("resolution_hours"),
    )
    return redirect(url_for("frontend.admin_sla", message=error or "SLA rule created successfully."))


@frontend_bp.post("/admin/sla/<int:rule_id>/edit")
def admin_edit_sla(rule_id):
    if not _require_role("admin"):
        return redirect(url_for("frontend.login_page"))
    rule, error = admin_service.update_sla(
        rule_id,
        request.form.get("response_hours"),
        request.form.get("resolution_hours"),
        None,
    )
    return redirect(url_for("frontend.admin_sla", message=error or "SLA rule updated successfully."))


@frontend_bp.post("/admin/sla/<int:rule_id>/status")
def admin_toggle_sla(rule_id):
    if not _require_role("admin"):
        return redirect(url_for("frontend.login_page"))
    active = request.form.get("is_active") == "true"
    rule, error = admin_service.update_sla(rule_id, None, None, active)
    return redirect(url_for("frontend.admin_sla", message=error or ("SLA activated." if active else "SLA deactivated.")))


@frontend_bp.get("/admin/reports")
def admin_reports():
    if not _require_role("admin"):
        return redirect(url_for("frontend.login_page"))
    return render_template(
        "admin/reports.html",
        ticket_report=admin_service.get_ticket_report(),
        sla_report=admin_service.get_sla_report(),
        overdue_report=admin_service.get_overdue_report(),
        agent_report=admin_service.get_agent_report(),
    )


# -------------------- EMPLOYEE --------------------

@frontend_bp.get("/employee/tickets/create")
def create_ticket_page():
    if not _require_role("employee"):
        return redirect(url_for("frontend.login_page"))
    return render_template(
        "employee/create_ticket.html",
        categories=_active_categories(),
        error=request.args.get("error"),
    )


@frontend_bp.post("/employee/tickets/create")
def create_ticket_submit():
    if not _require_role("employee"):
        return redirect(url_for("frontend.login_page"))

    data = {
        "title": request.form.get("title", "").strip(),
        "description": request.form.get("description", "").strip(),
        "category_id": request.form.get("category_id", type=int),
        "priority": request.form.get("priority", "medium"),
        "severity": request.form.get("severity", "medium"),
    }

    if not data["title"]:
        return redirect(url_for("frontend.create_ticket_page", error="Title is required"))
    if not data["description"]:
        return redirect(url_for("frontend.create_ticket_page", error="Description is required"))
    if not data["category_id"]:
        return redirect(url_for("frontend.create_ticket_page", error="Category is required"))

    try:
        ticket, error = ticket_service.create_ticket(data, current_user().id)
        if error:
            return render_template(
                "employee/create_ticket.html",
                categories=_active_categories(), error=error
            )
        return redirect(url_for("frontend.ticket_details", ticket_id=ticket.id))
    except Exception:
        db.session.rollback()
        return render_template(
            "employee/create_ticket.html",
            categories=_active_categories(),
            error="Unable to create ticket",
        )


@frontend_bp.get("/employee/dashboard")
def employee_dashboard():
    if not _require_role("employee"):
        return redirect(url_for("frontend.login_page"))

    page = max(request.args.get("page", 1, type=int), 1)
    per_page = min(max(request.args.get("per_page", 5, type=int), 1), 100)

    # Employee-side search and filters. These are forwarded to the
    # already-implemented TicketDAO filtering logic.
    search = request.args.get("search", "").strip()
    status = request.args.get("status", "").strip()
    priority = request.args.get("priority", "").strip()
    category_id = request.args.get("category_id", type=int)

    allowed_statuses = {"open", "assigned", "in_progress", "resolved", "closed"}
    allowed_priorities = {"low", "medium", "high", "critical"}

    if status not in allowed_statuses:
        status = None
    if priority not in allowed_priorities:
        priority = None

    tickets, total = ticket_service.get_tickets(
        user_id=current_user().id,
        role="employee",
        status=status,
        priority=priority,
        category_id=category_id,
        search=search or None,
        page=page,
        per_page=per_page,
    )
    total_pages = (total + per_page - 1) // per_page

    return render_template(
        "employee/dashboard.html",
        tickets=tickets,
        total_tickets=total,
        page=page,
        per_page=per_page,
        total_pages=total_pages,
        search=search,
        selected_status=status or "",
        selected_priority=priority or "",
        selected_category_id=category_id or "",
        categories=_active_categories(),
    )


@frontend_bp.get("/employee/tickets/<int:ticket_id>")
def ticket_details(ticket_id):
    if not _require_role("employee"):
        return redirect(url_for("frontend.login_page"))

    ticket = ticket_service.get_ticket(
        ticket_id, current_user().id, "employee"
    )
    if not ticket:
        return "You are not authorized to view this ticket", 403

    return render_template(
        "employee/ticket_details.html",
        ticket=ticket,
        comments=ticket_service.get_comments(ticket_id),
        history=ticket_service.get_history(ticket_id),
        attachments=ticket_service.get_attachments(ticket_id),
        feedback=ticket_service.ticket_dao.get_feedback(ticket_id),
        error=request.args.get("error"),
    )


@frontend_bp.post("/employee/tickets/<int:ticket_id>/comments")
def employee_add_comment(ticket_id):
    if not _require_role("employee"):
        return redirect(url_for("frontend.login_page"))

    ticket = ticket_service.get_ticket(ticket_id, current_user().id, "employee")
    if not ticket:
        return "You are not authorized to comment on this ticket", 403

    comment_text = request.form.get("comment", "").strip()
    if not comment_text:
        return redirect(url_for("frontend.ticket_details", ticket_id=ticket_id, error="Comment is required"))

    item, error = ticket_service.add_comment(ticket_id, current_user().id, comment_text)
    if error:
        return redirect(url_for("frontend.ticket_details", ticket_id=ticket_id, error=error))
    return redirect(url_for("frontend.ticket_details", ticket_id=ticket_id))


@frontend_bp.post("/employee/tickets/<int:ticket_id>/attachments")
def employee_upload_attachment(ticket_id):
    if not _require_role("employee"):
        return redirect(url_for("frontend.login_page"))
    ticket = ticket_service.get_ticket(ticket_id, current_user().id, "employee")
    if not ticket:
        return "You are not authorized to upload to this ticket", 403
    file = request.files.get("file")

    try:
        attachment, error = ticket_service.upload_attachment(
            ticket_id,
            current_user().id,
            file,
            current_app.config["UPLOAD_FOLDER"],
        )
    except Exception:
        db.session.rollback()
        return redirect(url_for(
            "frontend.ticket_details",
            ticket_id=ticket_id,
            error="Unable to upload the attachment. Please try again.",
            _anchor="attachments",
        ))

    if error:
        return redirect(url_for(
            "frontend.ticket_details",
            ticket_id=ticket_id,
            error=error,
            _anchor="attachments",
        ))
    return redirect(url_for(
        "frontend.ticket_details",
        ticket_id=ticket_id,
        _anchor="attachments",
        message="Attachment uploaded successfully.",
    ))


@frontend_bp.post("/employee/tickets/<int:ticket_id>/feedback")
def employee_submit_feedback(ticket_id):
    if not _require_role("employee"):
        return redirect(url_for("frontend.login_page"))
    ticket = ticket_service.get_ticket(ticket_id, current_user().id, "employee")
    if not ticket:
        return "You are not authorized to submit feedback for this ticket", 403
    rating = request.form.get("rating", type=int)
    comment = request.form.get("feedback_comment", "")
    feedback, error = ticket_service.add_feedback(
        ticket_id, current_user().id, rating, comment
    )
    if error:
        return redirect(url_for("frontend.ticket_details", ticket_id=ticket_id, error=error))
    return redirect(url_for("frontend.ticket_details", ticket_id=ticket_id, _anchor="feedback", message="Feedback submitted successfully."))


# -------------------- AGENT --------------------

@frontend_bp.get("/agent/dashboard")
def agent_dashboard():
    if not _require_role("agent"):
        return redirect(url_for("frontend.login_page"))

    page = max(request.args.get("page", 1, type=int), 1)
    per_page = min(max(request.args.get("per_page", 5, type=int), 1), 100)
    tickets, total = ticket_service.get_tickets(
        user_id=current_user().id, role="agent",
        page=page, per_page=per_page
    )
    total_pages = (total + per_page - 1) // per_page
    return render_template(
        "agent/dashboard.html",
        tickets=tickets, page=page, per_page=per_page, total_pages=total_pages
    )


@frontend_bp.get("/agent/tickets/<int:ticket_id>")
def agent_ticket_details(ticket_id):
    if not _require_role("agent"):
        return redirect(url_for("frontend.login_page"))

    ticket = ticket_service.get_ticket(ticket_id, current_user().id, "agent")
    if not ticket:
        return "You are not authorized to view this ticket", 403

    return render_template(
        "agent/ticket_details.html",
        ticket=ticket,
        comments=ticket_service.get_comments(ticket_id),
        history=ticket_service.get_history(ticket_id),
        attachments=ticket_service.get_attachments(ticket_id),
        error=request.args.get("error"),
    )


@frontend_bp.post("/agent/tickets/<int:ticket_id>/comments")
def agent_add_comment(ticket_id):
    if not _require_role("agent"):
        return redirect(url_for("frontend.login_page"))
    ticket = ticket_service.get_ticket(ticket_id, current_user().id, "agent")
    if not ticket:
        return "You are not authorized to comment on this ticket", 403
    text = request.form.get("comment", "").strip()
    if not text:
        return redirect(url_for("frontend.agent_ticket_details", ticket_id=ticket_id))
    _, error = ticket_service.add_comment(ticket_id, current_user().id, text)
    if error:
        return error, 400
    return redirect(url_for("frontend.agent_ticket_details", ticket_id=ticket_id))


@frontend_bp.post("/agent/tickets/<int:ticket_id>/status")
def agent_update_status(ticket_id):
    if not _require_role("agent"):
        return redirect(url_for("frontend.login_page"))
    ticket = ticket_service.get_ticket(ticket_id, current_user().id, "agent")
    if not ticket:
        return "You are not authorized to update this ticket", 403

    new_status = request.form.get("status", "").strip()
    _, error = ticket_service.change_status(ticket_id, new_status, current_user().id)
    if error:
        status = 403 if "not authorized" in error.lower() else 400
        return error, status
    return redirect(url_for("frontend.agent_ticket_details", ticket_id=ticket_id))


@frontend_bp.post("/agent/tickets/<int:ticket_id>/attachments")
def agent_upload_attachment(ticket_id):
    if not _require_role("agent"):
        return redirect(url_for("frontend.login_page"))
    ticket = ticket_service.get_ticket(ticket_id, current_user().id, "agent")
    if not ticket:
        return "You are not authorized to upload to this ticket", 403
    file = request.files.get("file")

    try:
        attachment, error = ticket_service.upload_attachment(
            ticket_id,
            current_user().id,
            file,
            current_app.config["UPLOAD_FOLDER"],
        )
    except Exception:
        db.session.rollback()
        return redirect(url_for(
            "frontend.agent_ticket_details",
            ticket_id=ticket_id,
            error="Unable to upload the attachment. Please try again.",
            _anchor="attachments",
        ))

    if error:
        if "not authorized" in error.lower():
            return error, 403
        return redirect(url_for(
            "frontend.agent_ticket_details",
            ticket_id=ticket_id,
            error=error,
            _anchor="attachments",
        ))

    return redirect(url_for(
        "frontend.agent_ticket_details",
        ticket_id=ticket_id,
        _anchor="attachments",
        message="Attachment uploaded successfully.",
    ))
# -------------------- SHARED ATTACHMENT DOWNLOAD --------------------

@frontend_bp.get("/tickets/<int:ticket_id>/attachments/<int:attachment_id>/download")
def download_attachment(ticket_id, attachment_id):
    from flask import send_file
    import os
    if not current_user():
        return redirect(url_for("frontend.login_page"))

    allowed, error = ticket_service.can_access_ticket(ticket_id, current_user().id)
    if not allowed:
        return error, 403 if error != "Ticket not found" else 404

    attachment = ticket_service.get_attachment_by_id(attachment_id)
    if not attachment:
        return "Attachment not found", 404
    if attachment.ticket_id != ticket_id:
        return "Attachment does not belong to this ticket", 404
    if not os.path.isfile(attachment.file_path):
        return "Attachment file not found", 404

    return send_file(
        attachment.file_path,
        as_attachment=True,
        download_name=attachment.original_filename,
        mimetype=attachment.content_type,
    )
