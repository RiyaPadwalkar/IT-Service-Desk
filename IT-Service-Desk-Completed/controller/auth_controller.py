from flask import Blueprint, jsonify, request
import logging

from service.auth_service import AuthService
from config.logging_config import audit_log
from utils.security import (
    clear_auth_cookie,
    create_access_token,
    current_user,
    login_required,
    set_auth_cookie,
)


bp = Blueprint("auth", __name__, url_prefix="/api/auth")
auth_service = AuthService()


@bp.post("/register")
def register():
    data = request.get_json(silent=True) or {}
    user, error = auth_service.register_employee(
        data.get("name"), data.get("email"), data.get("password")
    )
    if error:
        status = 409 if "already exists" in error.lower() else 400
        audit_log(
            "REGISTRATION_REJECTED source=api email=%s reason=%s",
            logging.WARNING,
        )
        return jsonify({"error": error}), status

    audit_log(
        "REGISTRATION_SUBMITTED source=api user_id=%s email=%s status=pending",
        logging.INFO,
    )

    return jsonify({
        "message": "Registration submitted for admin approval",
        "user": user.to_dict(),
    }), 201


@bp.post("/login")
def login():
    data = request.get_json(silent=True) or {}

    email = str(data.get("email", "")).strip().lower()
    password = data.get("password", "")

    if not email:
        return jsonify({"error": "Email is required"}), 400
    if not password:
        return jsonify({"error": "Password is required"}), 400

    existing_status = auth_service.registration_status(email)
    if existing_status == "pending":
        audit_log(
            "LOGIN_REJECTED reason=pending_approval email=%s",
            logging.WARNING,
        )
        return jsonify({"error": "Registration is pending admin approval"}), 403
    if existing_status == "rejected":
        audit_log(
            "LOGIN_REJECTED reason=registration_rejected email=%s",
            logging.WARNING,
        )
        return jsonify({"error": "Registration was rejected by an administrator"}), 403

    user = auth_service.authenticate(email, password)
    if not user:
        audit_log(
            "LOGIN_REJECTED reason=invalid_credentials email=%s",
            logging.WARNING,
        )
        return jsonify({"error": "Invalid email or password"}), 401

    access_token = create_access_token(user)
    audit_log(
        f"LOGIN_SUCCESS user_id={user.id} role={user.role.name if user.role else '-'}"
    )
    response = jsonify({
        "message": "Login successful",
        "access_token": access_token,
        "token_type": "Bearer",
        "user": user.to_dict(),
    })
    set_auth_cookie(response, access_token)
    return response, 200


@bp.get("/me")
@login_required
def me():
    return jsonify({"user": current_user().to_dict()}), 200


@bp.post("/logout")
@login_required
def logout():
    user = current_user()
    audit_log(
        f"LOGOUT user_id={user.id if user else '-'} "
        f"role={user.role.name if user and user.role else '-'}"
    )
    response = jsonify({"message": "Logout successful"})
    clear_auth_cookie(response)
    return response, 200
