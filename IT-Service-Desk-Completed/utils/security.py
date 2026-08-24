from datetime import datetime, timedelta, timezone
from functools import wraps

import jwt
from flask import current_app, jsonify, request

from dao.user_dao import UserDAO


class JWTAuthenticationError(Exception):
    """Raised when a request does not contain a valid JWT."""


def create_access_token(user):
    now = datetime.now(timezone.utc)
    expires = now + timedelta(
        minutes=int(current_app.config.get("JWT_ACCESS_TOKEN_EXPIRES_MINUTES", 120))
    )
    payload = {
        "sub": str(user.id),
        "role": user.role.name if user.role else None,
        "iat": now,
        "exp": expires,
    }
    return jwt.encode(
        payload,
        current_app.config["JWT_SECRET_KEY"],
        algorithm=current_app.config.get("JWT_ALGORITHM", "HS256"),
    )


def _token_from_request():
    authorization = request.headers.get("Authorization", "")
    if authorization.startswith("Bearer "):
        return authorization[7:].strip()
    return request.cookies.get(current_app.config.get("JWT_COOKIE_NAME", "access_token"))


def decode_access_token(token=None):
    token = token or _token_from_request()
    if not token:
        raise JWTAuthenticationError("Authentication required")

    try:
        return jwt.decode(
            token,
            current_app.config["JWT_SECRET_KEY"],
            algorithms=[current_app.config.get("JWT_ALGORITHM", "HS256")],
        )
    except jwt.ExpiredSignatureError as exc:
        raise JWTAuthenticationError("Token has expired") from exc
    except jwt.InvalidTokenError as exc:
        raise JWTAuthenticationError("Invalid authentication token") from exc


def current_user():
    """Return the authenticated user represented by the request JWT, if any."""
    try:
        payload = decode_access_token()
        user_id = int(payload["sub"])
    except (JWTAuthenticationError, KeyError, TypeError, ValueError):
        return None

    user = UserDAO().get_by_id(user_id)
    if not user:
        return None
    if not user.is_active:
        return None
    if getattr(user, "approval_status", "approved") != "approved":
        return None
    return user


def set_auth_cookie(response, token):
    response.set_cookie(
        current_app.config.get("JWT_COOKIE_NAME", "access_token"),
        token,
        httponly=True,
        secure=bool(current_app.config.get("JWT_COOKIE_SECURE", False)),
        samesite=current_app.config.get("JWT_COOKIE_SAMESITE", "Lax"),
        max_age=int(current_app.config.get("JWT_ACCESS_TOKEN_EXPIRES_MINUTES", 120)) * 60,
        path="/",
    )
    return response


def clear_auth_cookie(response):
    response.delete_cookie(
        current_app.config.get("JWT_COOKIE_NAME", "access_token"),
        path="/",
    )
    return response


def login_required(view):
    @wraps(view)
    def wrapped(*args, **kwargs):
        try:
            decode_access_token()
        except JWTAuthenticationError as exc:
            return jsonify({"error": str(exc)}), 401

        user = current_user()
        if not user:
            return jsonify({"error": "Authentication required"}), 401
        return view(*args, **kwargs)

    return wrapped


def roles_required(*roles):
    def decorator(view):
        @wraps(view)
        def wrapped(*args, **kwargs):
            user = current_user()
            if not user:
                return jsonify({"error": "Authentication required"}), 401
            if not user.role:
                return jsonify({"error": "User role not configured"}), 403
            if user.role.name not in roles:
                return jsonify({
                    "error": "Forbidden",
                    "required_roles": list(roles),
                    "current_role": user.role.name,
                }), 403
            return view(*args, **kwargs)
        return wrapped
    return decorator
