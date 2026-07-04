"""
Flask REST API — Smart Classroom Timetable Scheduler
----------------------------------------------------
Endpoints:
  POST   /api/schedule/generate        — run the scheduling engine
  GET    /api/schedule/runs            — list all schedule runs
  GET    /api/schedule/<run_id>        — get full timetable for a run
  GET    /api/timetable/section/<name> — section view (filtered by run)
  GET    /api/timetable/faculty/<name> — faculty view  (filtered by run)
  GET    /api/faculty                  — list all faculty
  POST   /api/faculty                  — add faculty
  GET    /api/rooms                    — list all rooms
  POST   /api/rooms                    — add room
  GET    /api/subjects                 — list all subjects
  POST   /api/subjects                 — add subject
  GET    /api/sections                 — list all sections
  POST   /api/sections                 — add section
  GET    /api/stats                    — dashboard statistics
  GET    /                             — serve the frontend
"""

import os
import sys
from flask import Flask, jsonify, request, send_from_directory
from flask_cors import CORS

# Allow running from project root
sys.path.insert(0, os.path.dirname(__file__))

from database.models import (DatabaseManager, Faculty, Room, Section,
                              ScheduleRun, Subject, TimetableEntry)
from scheduler.engine import SchedulingEngine

# ─────────────────────────────────────────────────────────────────────────────
# App Initialization
# ─────────────────────────────────────────────────────────────────────────────

BASE_DIR = os.path.dirname(os.path.abspath(__file__))
FRONTEND_DIR = os.path.join(os.path.dirname(BASE_DIR), "frontend")
DB_PATH = os.path.join(BASE_DIR, "classroom.db")

app = Flask(__name__, static_folder=FRONTEND_DIR, static_url_path="")
CORS(app)

db = DatabaseManager(DB_PATH)
db.seed_sample_data()          # Idempotent — only inserts if empty
engine = SchedulingEngine(db)


# ─────────────────────────────────────────────────────────────────────────────
# Helpers
# ─────────────────────────────────────────────────────────────────────────────

def ok(data, code=200):
    return jsonify({"success": True, "data": data}), code

def err(msg, code=400):
    return jsonify({"success": False, "error": msg}), code


# ─────────────────────────────────────────────────────────────────────────────
# Frontend Serve
# ─────────────────────────────────────────────────────────────────────────────

@app.route("/")
def index():
    return send_from_directory(FRONTEND_DIR, "index.html")


# ─────────────────────────────────────────────────────────────────────────────
# Scheduling
# ─────────────────────────────────────────────────────────────────────────────

@app.route("/api/schedule/generate", methods=["POST"])
def generate_schedule():
    body  = request.get_json(silent=True) or {}
    label = body.get("label", "Schedule " + __import__("datetime").datetime.now().strftime("%Y-%m-%d %H:%M"))
    try:
        result = engine.generate_timetable(label)
        return ok(result, 201)
    except RuntimeError as e:
        return err(str(e))
    except Exception as e:
        return err(f"Unexpected error: {e}", 500)


@app.route("/api/schedule/runs", methods=["GET"])
def list_runs():
    return ok(engine.get_all_runs())


@app.route("/api/schedule/<int:run_id>", methods=["GET"])
def get_run_timetable(run_id: int):
    with db.get_session() as session:
        entries = session.query(TimetableEntry).filter_by(run_id=run_id).all()
        if not entries:
            return err("No timetable found for this run", 404)
        return ok([e.to_dict() for e in entries])


# ─────────────────────────────────────────────────────────────────────────────
# Filtered Timetable Views
# ─────────────────────────────────────────────────────────────────────────────

@app.route("/api/timetable/section/<section_name>", methods=["GET"])
def section_timetable(section_name: str):
    run_id = request.args.get("run_id", type=int)
    if run_id is None:
        return err("run_id query param required")
    return ok(engine.get_timetable_for_section(run_id, section_name))


@app.route("/api/timetable/faculty/<faculty_name>", methods=["GET"])
def faculty_timetable(faculty_name: str):
    run_id = request.args.get("run_id", type=int)
    if run_id is None:
        return err("run_id query param required")
    return ok(engine.get_timetable_for_faculty(run_id, faculty_name))


# ─────────────────────────────────────────────────────────────────────────────
# Faculty CRUD
# ─────────────────────────────────────────────────────────────────────────────

@app.route("/api/faculty", methods=["GET"])
def list_faculty():
    with db.get_session() as session:
        all_f = session.query(Faculty).filter_by(is_active=True).all()
        return ok([f.to_dict() for f in all_f])


@app.route("/api/faculty", methods=["POST"])
def add_faculty():
    body = request.get_json(silent=True) or {}
    required = ("name", "email", "department")
    missing = [f for f in required if not body.get(f)]
    if missing:
        return err(f"Missing fields: {missing}")
    with db.get_session() as session:
        f = Faculty(
            name=body["name"], email=body["email"],
            department=body["department"],
            specialization=body.get("specialization", ""),
            max_hours_per_week=body.get("max_hours_per_week", 20),
        )
        import json
        avail = body.get("availability", {})
        f.availability = avail if avail else {
            d: list(range(1, 9))
            for d in ["Monday","Tuesday","Wednesday","Thursday","Friday"]
        }
        session.add(f)
        session.commit()
        return ok(f.to_dict(), 201)


@app.route("/api/faculty/<int:fid>", methods=["DELETE"])
def delete_faculty(fid: int):
    with db.get_session() as session:
        f = session.get(Faculty, fid)
        if not f:
            return err("Faculty not found", 404)
        f.is_active = False
        session.commit()
        return ok({"deleted": fid})


# ─────────────────────────────────────────────────────────────────────────────
# Rooms CRUD
# ─────────────────────────────────────────────────────────────────────────────

@app.route("/api/rooms", methods=["GET"])
def list_rooms():
    with db.get_session() as session:
        rooms = session.query(Room).filter_by(is_active=True).all()
        return ok([r.to_dict() for r in rooms])


@app.route("/api/rooms", methods=["POST"])
def add_room():
    body = request.get_json(silent=True) or {}
    if not body.get("room_number") or not body.get("capacity"):
        return err("room_number and capacity are required")
    with db.get_session() as session:
        r = Room(
            room_number=body["room_number"],
            building=body.get("building", "Main"),
            capacity=int(body["capacity"]),
            room_type=body.get("room_type", "lecture"),
            has_projector=body.get("has_projector", True),
            has_ac=body.get("has_ac", False),
        )
        session.add(r)
        session.commit()
        return ok(r.to_dict(), 201)


# ─────────────────────────────────────────────────────────────────────────────
# Subjects CRUD
# ─────────────────────────────────────────────────────────────────────────────

@app.route("/api/subjects", methods=["GET"])
def list_subjects():
    with db.get_session() as session:
        subjs = session.query(Subject).filter_by(is_active=True).all()
        return ok([s.to_dict() for s in subjs])


@app.route("/api/subjects", methods=["POST"])
def add_subject():
    body = request.get_json(silent=True) or {}
    if not body.get("code") or not body.get("name"):
        return err("code and name are required")
    with db.get_session() as session:
        s = Subject(
            code=body["code"], name=body["name"],
            department=body.get("department", "CSE"),
            credit_hours=body.get("credit_hours", 3),
            hours_per_week=body.get("hours_per_week", 3),
            room_type_required=body.get("room_type_required", "lecture"),
            min_room_capacity=body.get("min_room_capacity", 30),
            semester=body.get("semester", 1),
        )
        session.add(s)
        session.commit()
        return ok(s.to_dict(), 201)


# ─────────────────────────────────────────────────────────────────────────────
# Sections CRUD
# ─────────────────────────────────────────────────────────────────────────────

@app.route("/api/sections", methods=["GET"])
def list_sections():
    with db.get_session() as session:
        secs = session.query(Section).filter_by(is_active=True).all()
        return ok([s.to_dict() for s in secs])


@app.route("/api/sections", methods=["POST"])
def add_section():
    body = request.get_json(silent=True) or {}
    if not body.get("name"):
        return err("name is required")
    with db.get_session() as session:
        s = Section(
            name=body["name"],
            department=body.get("department", "CSE"),
            semester=body.get("semester", 1),
            strength=body.get("strength", 60),
        )
        session.add(s)
        session.commit()
        return ok(s.to_dict(), 201)


# ─────────────────────────────────────────────────────────────────────────────
# Dashboard Stats
# ─────────────────────────────────────────────────────────────────────────────

@app.route("/api/stats", methods=["GET"])
def dashboard_stats():
    with db.get_session() as session:
        runs = session.query(ScheduleRun).filter_by(status="success").all()
        latest_run = runs[0] if runs else None

        stats = {
            "faculty_count":   session.query(Faculty).filter_by(is_active=True).count(),
            "room_count":      session.query(Room).filter_by(is_active=True).count(),
            "subject_count":   session.query(Subject).filter_by(is_active=True).count(),
            "section_count":   session.query(Section).filter_by(is_active=True).count(),
            "total_runs":      len(runs),
            "latest_run":      latest_run.to_dict() if latest_run else None,
            "total_scheduled": sum(r.total_slots for r in runs),
        }
        return ok(stats)


# ─────────────────────────────────────────────────────────────────────────────
# Entry Point
# ─────────────────────────────────────────────────────────────────────────────

if __name__ == "__main__":
    print("=" * 60)
    print("  Smart Classroom & Timetable Scheduler — API Server")
    print("  Running at http://localhost:5000")
    print("=" * 60)
    app.run(host="0.0.0.0", port=5000, debug=True)
