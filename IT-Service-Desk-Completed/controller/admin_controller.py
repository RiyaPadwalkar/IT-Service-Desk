from flask import Blueprint, jsonify, request
from config.database import db
from models.ticket import Ticket
from models.ticket_category import TicketCategory
from models.sla_rule import SLARule
from models.user import User
from models.role import Role
from service.admin_service import AdminService
from service.ticket_service import TicketService
from utils.security import login_required, roles_required

bp = Blueprint("admin", __name__, url_prefix="/api/admin")
admin_service = AdminService()
ticket_service = TicketService()


def _agent_dict(user):
    return user.to_dict()


@bp.get("/test")
@login_required
@roles_required("admin")
def admin_test():
    return jsonify({"message": "Admin API is working"}), 200


@bp.get("/registrations/pending")
@login_required
@roles_required("admin")
def pending_registrations():
    users = admin_service.get_pending_employee_registrations()
    return jsonify({"registrations": [u.to_dict() for u in users]}), 200


@bp.patch("/registrations/<int:user_id>/approve")
@login_required
@roles_required("admin")
def approve_registration(user_id):
    user, error = admin_service.approve_employee(user_id)
    if error:
        return jsonify({"error": error}), 400
    return jsonify({
        "message": "Employee registration approved",
        "user": user.to_dict(),
    }), 200


@bp.patch("/registrations/<int:user_id>/reject")
@login_required
@roles_required("admin")
def reject_registration(user_id):
    user, error = admin_service.reject_employee(user_id)
    if error:
        return jsonify({"error": error}), 400
    return jsonify({
        "message": "Employee registration rejected",
        "user": user.to_dict(),
    }), 200


@bp.get("/agents")
@login_required
@roles_required("admin")
def agents():
    rows = db.session.execute(
        db.select(User).join(Role)
        .where(Role.name == "agent")
        .order_by(User.id)
    ).scalars().all()
    return jsonify({"agents": [_agent_dict(u) for u in rows]}), 200


@bp.post("/agents")
@login_required
@roles_required("admin")
def create_agent():
    data = request.get_json(silent=True) or {}
    user, error = admin_service.create_agent(
        data.get("name"), data.get("email"), data.get("password")
    )
    if error:
        return jsonify({"error": error}), 400
    return jsonify({"message": "Agent created", "agent": user.to_dict()}), 201


@bp.put("/agents/<int:agent_id>")
@login_required
@roles_required("admin")
def update_agent(agent_id):
    data = request.get_json(silent=True) or {}
    user, error = admin_service.update_agent(
        agent_id, data.get("name"), data.get("email")
    )
    if error:
        return jsonify({"error": error}), 400
    return jsonify({"message": "Agent updated", "agent": user.to_dict()}), 200


@bp.patch("/agents/<int:agent_id>/status")
@login_required
@roles_required("admin")
def update_agent_status(agent_id):
    data = request.get_json(silent=True) or {}
    if "is_active" not in data or not isinstance(data["is_active"], bool):
        return jsonify({"error": "is_active must be boolean"}), 400
    user, error = admin_service.set_agent_active(agent_id, data["is_active"])
    if error:
        return jsonify({"error": error}), 400
    return jsonify({"message": "Agent status updated", "agent": user.to_dict()}), 200


@bp.get("/categories")
@login_required
@roles_required("admin")
def categories():
    rows = db.session.execute(
        db.select(TicketCategory).order_by(TicketCategory.id)
    ).scalars().all()
    return jsonify({"categories": [{
        "id": c.id, "name": c.name, "description": c.description,
        "is_active": c.is_active
    } for c in rows]}), 200


@bp.post("/categories")
@login_required
@roles_required("admin")
def create_category():
    data = request.get_json(silent=True) or {}
    name = str(data.get("name", "")).strip()
    description = str(data.get("description", "")).strip()
    if not name:
        return jsonify({"error": "Category name is required"}), 400
    if db.session.execute(
        db.select(TicketCategory).where(TicketCategory.name == name)
    ).scalar_one_or_none():
        return jsonify({"error": "Category already exists"}), 400
    c = TicketCategory(name=name, description=description, is_active=True)
    db.session.add(c)
    db.session.commit()
    return jsonify({"message": "Category created", "category": {
        "id": c.id, "name": c.name, "description": c.description,
        "is_active": c.is_active
    }}), 201


@bp.put("/categories/<int:category_id>")
@login_required
@roles_required("admin")
def update_category(category_id):
    data = request.get_json(silent=True) or {}
    category, error = admin_service.update_category(
        category_id,
        data.get("name") if "name" in data else None,
        data.get("description") if "description" in data else None,
        data.get("is_active") if "is_active" in data else None,
    )
    if error:
        return jsonify({"error": error}), 400
    return jsonify({"message": "Category updated", "category": {
        "id": category.id, "name": category.name,
        "description": category.description, "is_active": category.is_active
    }}), 200


@bp.get("/sla")
@login_required
@roles_required("admin")
def sla():
    rows = db.session.execute(
        db.select(SLARule).order_by(SLARule.id)
    ).scalars().all()
    return jsonify({"sla_rules": [{
        "id": r.id, "priority": r.priority,
        "response_hours": r.response_hours,
        "resolution_hours": r.resolution_hours,
        "is_active": r.is_active
    } for r in rows]}), 200


@bp.post("/sla")
@login_required
@roles_required("admin")
def create_sla():
    data = request.get_json(silent=True) or {}
    rule, error = admin_service.create_sla(
        data.get("priority"), data.get("response_hours"), data.get("resolution_hours")
    )
    if error:
        return jsonify({"error": error}), 400
    return jsonify({"message": "SLA rule created", "sla_rule": {
        "id": rule.id, "priority": rule.priority,
        "response_hours": rule.response_hours,
        "resolution_hours": rule.resolution_hours,
        "is_active": rule.is_active
    }}), 201


@bp.put("/sla/<int:rule_id>")
@login_required
@roles_required("admin")
def update_sla(rule_id):
    data = request.get_json(silent=True) or {}
    rule, error = admin_service.update_sla(
        rule_id,
        data.get("response_hours") if "response_hours" in data else None,
        data.get("resolution_hours") if "resolution_hours" in data else None,
        data.get("is_active") if "is_active" in data else None,
    )
    if error:
        return jsonify({"error": error}), 400
    return jsonify({"message": "SLA rule updated", "sla_rule": {
        "id": rule.id, "priority": rule.priority,
        "response_hours": rule.response_hours,
        "resolution_hours": rule.resolution_hours,
        "is_active": rule.is_active
    }}), 200


@bp.get("/dashboard")
@login_required
@roles_required("admin")
def dashboard():
    try:
        return jsonify({
            "message": "Admin dashboard data",
            "dashboard": ticket_service.get_dashboard_statistics(),
        }), 200
    except Exception as error:
        return jsonify({"error": "Unable to retrieve dashboard statistics",
                        "details": str(error)}), 500


@bp.get("/reports/tickets")
@login_required
@roles_required("admin")
def ticket_report():
    try:
        report = admin_service.get_ticket_report()
        return jsonify({
            "message": "Ticket report retrieved successfully",
            "report": {
                "total_tickets": report["total_tickets"],
                "by_status": [
                    {"status": status, "count": count}
                    for status, count in sorted(report["status_counts"].items())
                ],
                "by_priority": [
                    {"priority": priority, "count": count}
                    for priority, count in sorted(report["priority_counts"].items())
                ],
                "by_category": [
                    {"category": category, "count": count}
                    for category, count in sorted(report["category_counts"].items())
                ],
                # Dictionary forms are also exposed for frontend/report consumers.
                "status_counts": report["status_counts"],
                "priority_counts": report["priority_counts"],
                "category_counts": report["category_counts"],
            },
        }), 200
    except Exception as error:
        return jsonify({"error": "Unable to retrieve ticket report",
                        "details": str(error)}), 500


@bp.get("/reports/sla")
@login_required
@roles_required("admin")
def sla_report():
    try:
        return jsonify({
            "message": "SLA report retrieved successfully",
            "report": admin_service.get_sla_report(),
        }), 200
    except Exception as error:
        return jsonify({"error": "Unable to retrieve SLA report",
                        "details": str(error)}), 500


@bp.get("/reports/overdue")
@login_required
@roles_required("admin")
def overdue_report():
    try:
        tickets = admin_service.get_overdue_report()
        return jsonify({
            "message": "Overdue ticket report retrieved successfully",
            "count": len(tickets),
            "tickets": tickets,
        }), 200
    except Exception as error:
        return jsonify({"error": "Unable to retrieve overdue tickets",
                        "details": str(error)}), 500


@bp.get("/reports/agents")
@login_required
@roles_required("admin")
def agent_report():
    try:
        return jsonify({
            "message": "Agent workload report retrieved successfully",
            "agents": admin_service.get_agent_report(),
        }), 200
    except Exception as error:
        return jsonify({"error": "Unable to retrieve agent workload report",
                        "details": str(error)}), 500
