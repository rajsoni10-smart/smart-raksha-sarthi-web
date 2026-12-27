import base64
import json
import os
from datetime import datetime, timezone

import firebase_admin
from firebase_admin import credentials, firestore
from flask import Flask, g, jsonify, render_template, request

from auth_bp import auth_bp, require_auth
from sms_service import send_sms_alert


def init_firestore():
    if not firebase_admin._apps:
       def init_firestore():
    if not firebase_admin._apps:
        b64_json = os.getenv("FIREBASE_SERVICE_ACCOUNT_B64", "").strip()
        raw_json = os.getenv("FIREBASE_SERVICE_ACCOUNT_JSON", "").strip()

        if b64_json:
            info = json.loads(base64.b64decode(b64_json).decode("utf-8"))
            cred = credentials.Certificate(info)
        elif raw_json:
            cred = credentials.Certificate(json.loads(raw_json))
        else:
            cred_path = os.getenv("FIREBASE_CREDENTIALS_PATH", "firebase-key.json")
            cred = credentials.Certificate(cred_path)

        firebase_admin.initialize_app(cred)
    return firestore.client()

        firebase_admin.initialize_app(cred)
    return firestore.client()


def create_app() -> Flask:
    app = Flask(__name__)
    app.secret_key = os.getenv("FLASK_SECRET_KEY", "change-this-in-render")
    app.config["FIRESTORE_DB"] = init_firestore()

    app.register_blueprint(auth_bp)

    @app.get("/")
    def index():
        return render_template("index.html")

    @app.get("/health")
    def health():
        return jsonify({"status": "ok", "service": "Smart Raksha Sarthi"})

    @app.get("/api/dashboard")
    @require_auth(allowed_roles={"admin", "parent"})
    def dashboard():
        requested_uid = (request.args.get("student_uid") or "").strip().upper()
        role = g.auth["role"]

        if role == "parent":
            allowed_uid = (g.auth.get("student_uid") or "").upper()
            if requested_uid and requested_uid != allowed_uid:
                return jsonify({"error": "Forbidden for this student UID"}), 403
            target_uid = allowed_uid
        else:
            target_uid = requested_uid or None

        db = app.config["FIRESTORE_DB"]
        recent_scans = []
        scans_ref = db.collection("scan_logs").order_by(
            "timestamp", direction=firestore.Query.DESCENDING
        )

        if target_uid:
            scans_ref = scans_ref.where("student_uid", "==", target_uid)

        for doc in scans_ref.limit(20).stream():
            item = doc.to_dict() or {}
            ts = item.get("timestamp")
            recent_scans.append({
                "student_uid": item.get("student_uid"),
                "event": item.get("event"),
                "timestamp": ts.isoformat() if hasattr(ts, "isoformat") else str(ts),
            })

        return jsonify({
            "role": role,
            "student_uid": target_uid,
            "must_change_pin": g.auth["must_change_pin"],
            "recent_scans": recent_scans,
        })

    @app.post("/api/device/rfid-scan")
    def device_rfid_scan():
        device_key = (request.headers.get("X-Device-Key") or "").strip()
        expected_key = os.getenv("ESP32_DEVICE_KEY", "").strip()
        if not expected_key or device_key != expected_key:
            return jsonify({"error": "Unauthorized device"}), 401

        payload = request.get_json(silent=True) or {}
        student_uid = (payload.get("student_uid") or "").strip().upper()
        event_type = (payload.get("event") or "BOARDED").strip().upper()

        if not student_uid:
            return jsonify({"error": "student_uid required"}), 400

        db = app.config["FIRESTORE_DB"]
        now = datetime.now(timezone.utc)

        # Scan log save karein (Web App dashboard ke liye)
        db.collection("scan_logs").add({
            "student_uid": student_uid,
            "event": event_type,
            "timestamp": now,
        })

        # Parent ko SMS bhejne ke liye Firestore check karein
        doc = db.collection("parent_accounts").document(student_uid).get()
        if not doc.exists:
            return jsonify({
                "status": "logged_no_parent",
                "student_uid": student_uid,
                "event": event_type,
            }), 200

        parent_data = doc.to_dict() or {}
        phone = parent_data.get("phone", "")
        student_name = parent_data.get("student_name", student_uid)

        ok, info = send_sms_alert(
            phone,
            f"Smart Raksha Sarthi: {student_name} ({student_uid}) {event_type}.",
        )
        if not ok:
            return jsonify({
                "status": "logged_sms_failed",
                "error": info,
            }), 200

        return jsonify({
            "status": "sms_sent",
            "sid": info,
            "student_uid": student_uid,
            "event": event_type,
        }), 200

    return app


app = create_app()
