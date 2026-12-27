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
        b64_json = os.getenv("FIREBASE_SERVICE_ACCOUNT_B64", "ewogICJ0eXBlIjogInNlcnZpY2VfYWNjb3VudCIsCiAgInByb2plY3RfaWQiOiAic21hcnQtcmFrc2hhLXNhcnRoaS13ZWIiLAogICJwcml2YXRlX2tleV9pZCI6ICI3NTM4ZDk0MTE5MTAzZGE2NzlhYThlODc0MzYwNTZkMjQ0Zjc1YmY5IiwKICAicHJpdmF0ZV9rZXkiOiAiLS0tLS1CRUdJTiBQUklWQVRFIEtFWS0tLS0tXG5NSUlFdmdJQkFEQU5CZ2txaGtpRzl3MEJBUUVGQUFTQ0JLZ3dnZ1NrQWdFQUFvSUJBUURTV1J0M0hPaVRJRHBpXG51TnJhN21adE1LNUNQMWRIQms3eFN2U0JXa3lxM1NWOFUvTWV3Z2pveHhSV1g2SGx1eVlneDY2VTdpWElkM1lGXG52YVprQWRzZDMrcWhJM2QyaGU0NEIvTEN5SzlrUGJRWTM5MFNoZ09WcWdNdmxJTEFvWkZ6VTFNN0VKL1pQendjXG5McEhzTFhCUlkyNHh0WTRVYVJsQ1lUSzVFMnpNbTRCZm44bGoxN054ci9BSE9qSm50cHp4OWxRSk5NV3QvUWR4XG5Ob2FHakVqc2ZFMDlzU0ZvWGpIMWFFZWVrcER6ZHBMOVRRMERvWlFwNnNuQ1IvblRKVTE5b3FzN284UnorbFVNXG5WTzRxNTRIdjZWQXNndTQ2WkZYeVdnUnB3UGV6ZnpZQ2IzclZBOTVIUk9mLzZ5WW5HbVdFdzl0NVJzdldzUVIxXG44dnlhei9WekFnTUJBQUVDZ2dFQVYrOXJkWFN1Mzg3QnljS1lyNXlwVWkxZk5BK3h4MTNpUTZvL3BCSGhhaTZ3XG5QSlVGMW81c1ZnL2Z0eW9janVNWmtldVlWdWRtQVRPN3NiT3lheTJCY2pCSk1Kc1lsb0p2NzVtWENZb0hGS05jXG45bWNqenRvYWhvYy85TFNqb3E4SWxNczVTTUJ1NnMydUxlUGtHZlYyOW5kWU9reTVmRnZoZE9nWVlkbTJpcVFXXG5mdDVKSGd2R0tmaUFwT0cwbTBQVXowc0t4dEJORnkzOTQxTzgydmJWOGpGaEVCODRFQlY1c3RucUlCK0xSc0U1XG5UYmpMT1VaOFh5ajcxSDFiK2l1TkxxMkRCUGtYT1JyRWpXVTZpZVl4c25RZVZTSVVRSUFGQUdVNFFUcEZ3RHMyXG5XQUpXZUlnODV5R2E3Y2UzSWlyOG5ZL2d5dTlqbXd1eS9Jb0R1SUx6Y1FLQmdRRCtxR1pDVjlvaXJNNzNGVWZzXG5XdXJuWlphYko5MjNPaUlXcGIycHRCUXhSandlS0VwWE84anlkNXlXd2VSd3NYM0h4bHkraDRkUjZ4SkZTR3E2XG5XSmFiWUFKblJ3cXg1YWRQTm81ZXZ0UGVkUlduNDhYbEZQWlUwaDF1UDVZSXAyL2FSeHRObnJmc3dtcWorNndEXG5rd1V2ZlpOQTBlTHZYajM1WWN0L0Q5MWNVUUtCZ1FEVGRPd2RBUml6OUxvNkVGOGdMeHlpMnN0TVRpVUVHRkpLXG5Ndms1RTlMSDFvdmdhWmVlakpyOHVkM2RjUWIrQmdIYlcxS3diN2wvRjNzdms5TVdOZ2RpR05FWVRRSlNEMkMvXG5YdjBLWXc3Q21sNXduWW83NGdpK2pTSWZpaHhkNXovK0l1WlgvV0dDZ245em16SSs5akZnS2YzSXJkaFQvbXlmXG5xd3lYYk5nNGd3S0JnUUR0S2hKS1dSMHJTL3RZTzdhSEZjbE5oZHYwVmZWMERpenZJSjU1Yk4rZFlFYmU0ekVRXG4rdm5UYnJnajR5R0lIcFVBdCtscC9EaDNmMUM5dTRyQ1QzeTc2WGR6amNNVkdNZHZ5MlJlTXFTSXVreFgxcFpZXG5HZVNyN0I5Q3JPOWkwZVVteVRCUllxN3lUY0laUkdyWHpWVjMvQ0JtcnRJRmthUndHN2IwZCtiMWNRS0JnRnVLXG5LMGpuRjUyWDNTS1R3Y3A1K3FpWmxSYkVZWXZqUjRSdGlxeGw0NEsxWXpwVUc5bjhQb0FYcW05WnBkQkVJM3VsXG5qaWRwUm1FNWRnK0RyQWJhZnRtOXFvOGRqMXFjNDZJVTZmQWNMK0NZMlRkaFM5MWVuYkI0QW9TcTBscm9hRENKXG5SVFJrTVZsQlN4RnQ1eE9RbXBGcHZENnEyNUtJK3Rjb1Fqd3ZWMjhuQW9HQkFNSkswdi82VWVYUTlNMUVpWFJLXG44ajBZYzRuNTQwZ0JRMUpPa08vQ29ham1kdS9TK2RabE5RbExOeWgvaXRzeG85aDhDVUNXcU9lYXJSRlpQeWpHXG4yaXkzU3lPaG5paldWSlpIYTR0TTJ3Z2dJUW1GekJtSXZSRTcrWWN4U2VrQ1g5VWpOVkQ3dW5CZzZJeHhwZncxXG5oMUVTZUxaRitkR0dMdXEvam12ZEYwNnRcbi0tLS0tRU5EIFBSSVZBVEUgS0VZLS0tLS1cbiIsCiAgImNsaWVudF9lbWFpbCI6ICJmaXJlYmFzZS1hZG1pbnNkay1mYnN2Y0BzbWFydC1yYWtzaGEtc2FydGhpLXdlYi5pYW0uZ3NlcnZpY2VhY2NvdW50LmNvbSIsCiAgImNsaWVudF9pZCI6ICIxMDM2NTQyMDYzMzQ3MjE0NjQ0OTQiLAogICJhdXRoX3VyaSI6ICJodHRwczovL2FjY291bnRzLmdvb2dsZS5jb20vby9vYXV0aDIvYXV0aCIsCiAgInRva2VuX3VyaSI6ICJodHRwczovL29hdXRoMi5nb29nbGVhcGlzLmNvbS90b2tlbiIsCiAgImF1dGhfcHJvdmlkZXJfeDUwOV9jZXJ0X3VybCI6ICJodHRwczovL3d3dy5nb29nbGVhcGlzLmNvbS9vYXV0aDIvdjEvY2VydHMiLAogICJjbGllbnRfeDUwOV9jZXJ0X3VybCI6ICJodHRwczovL3d3dy5nb29nbGVhcGlzLmNvbS9yb2JvdC92MS9tZXRhZGF0YS94NTA5L2ZpcmViYXNlLWFkbWluc2RrLWZic3ZjJTQwc21hcnQtcmFrc2hhLXNhcnRoaS13ZWIuaWFtLmdzZXJ2aWNlYWNjb3VudC5jb20iLAogICJ1bml2ZXJzZV9kb21haW4iOiAiZ29vZ2xlYXBpcy5jb20iCn0K").strip()
        raw_json = os.getenv("FIREBASE_SERVICE_ACCOUNT_JSON", "smart-raksha-sarthi-web").strip()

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
