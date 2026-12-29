import os
from functools import wraps
from flask import Blueprint, g, jsonify, request, session

auth_bp = Blueprint("auth_bp", __name__)


def require_auth(allowed_roles=None):
    def decorator(fn):
        @wraps(fn)
        def wrapper(*args, **kwargs):
            role = session.get("role")
            if not role:
                return jsonify({"error": "Unauthorized"}), 401
            if allowed_roles and role not in allowed_roles:
                return jsonify({"error": "Forbidden"}), 403
            g.auth = {
                "role": role,
                "student_uid": session.get("student_uid"),
                "must_change_pin": bool(session.get("must_change_pin", False)),
            }
            return fn(*args, **kwargs)

        return wrapper

    return decorator


@auth_bp.post("/api/auth/login")
def login():
    data = request.get_json(silent=True) or {}
    role = (data.get("role") or "").strip().lower()
    pin = (data.get("pin") or "").strip()
    student_uid = (
        data.get("student_uid") or data.get("identifier") or ""
    ).strip().upper()

    admin_pin = os.getenv("ADMIN_PIN", "1234").strip()
    if role == "admin" and pin == admin_pin:
        session.clear()
        session["role"] = "admin"
        session["must_change_pin"] = False
        return jsonify({"ok": True, "role": "admin", "authenticated": True}), 200

    if role == "parent" and student_uid and pin:
        session.clear()
        session["role"] = "parent"
        session["student_uid"] = student_uid
        session["must_change_pin"] = False
        return jsonify({
            "ok": True,
            "role": "parent",
            "student_uid": student_uid,
            "authenticated": True,
        }), 200

    return jsonify({"error": "Invalid credentials"}), 401

    if role == "parent" and student_uid and pin:
        session.clear()
        session["role"] = "parent"
        session["student_uid"] = student_uid
        session["must_change_pin"] = False
        return jsonify({
            "ok": True,
            "role": "parent",
            "student_uid": student_uid,
            "authenticated": True,
        }), 200

    return jsonify({"error": "Invalid credentials"}), 401


@auth_bp.post("/api/auth/logout")
def logout():
    session.clear()
    return jsonify({"ok": True}), 200
