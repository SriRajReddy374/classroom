#!/usr/bin/env python3
"""
run.py — entry point that avoids relative-import issues.
Run from the project root:  python run.py
"""
import sys, os
sys.path.insert(0, os.path.join(os.path.dirname(__file__), 'backend'))

# Patch relative imports in engine.py to absolute ones
from backend.database.models import DatabaseManager
from backend.scheduler.engine import SchedulingEngine

import json
from datetime import datetime
from flask import Flask, jsonify, request, send_from_directory
from flask_cors import CORS

# ── same setup as app.py but with absolute imports ─────────────
BASE_DIR     = os.path.join(os.path.dirname(__file__), 'backend')
FRONTEND_DIR = os.path.join(os.path.dirname(__file__), 'frontend')
DB_PATH      = os.path.join(BASE_DIR, 'classroom.db')

app = Flask(__name__, static_folder=FRONTEND_DIR, static_url_path='')
CORS(app)

db     = DatabaseManager(DB_PATH)
db.seed_sample_data()
engine = SchedulingEngine(db)

def ok(data, code=200):  return jsonify({'success':True,'data':data}), code
def err(msg, code=400):  return jsonify({'success':False,'error':msg}), code

@app.route('/')
def index(): return send_from_directory(FRONTEND_DIR, 'index.html')

# ── Scheduling ─────────────────────────────────────────────────
@app.route('/api/schedule/generate', methods=['POST'])
def generate_schedule():
    body  = request.get_json(silent=True) or {}
    label = body.get('label', 'Schedule ' + datetime.now().strftime('%Y-%m-%d %H:%M'))
    try:    return ok(engine.generate_timetable(label), 201)
    except RuntimeError as e: return err(str(e))
    except Exception   as e: return err(f'Unexpected: {e}', 500)

@app.route('/api/schedule/runs')
def list_runs(): return ok(engine.get_all_runs())

@app.route('/api/schedule/<int:run_id>')
def get_run(run_id):
    from backend.database.models import TimetableEntry
    with db.get_session() as s:
        entries = s.query(TimetableEntry).filter_by(run_id=run_id).all()
        if not entries: return err('No timetable for this run', 404)
        return ok([e.to_dict() for e in entries])

# ── Faculty ────────────────────────────────────────────────────
@app.route('/api/faculty', methods=['GET','POST'])
def faculty():
    from backend.database.models import Faculty
    if request.method == 'GET':
        with db.get_session() as s:
            return ok([f.to_dict() for f in s.query(Faculty).filter_by(is_active=True).all()])
    body = request.get_json(silent=True) or {}
    if not body.get('name') or not body.get('email') or not body.get('department'):
        return err('name, email, department required')
    with db.get_session() as s:
        f = Faculty(name=body['name'], email=body['email'], department=body['department'],
                    specialization=body.get('specialization',''),
                    max_hours_per_week=body.get('max_hours_per_week',20))
        avail = body.get('availability') or {d:list(range(1,9)) for d in ['Monday','Tuesday','Wednesday','Thursday','Friday']}
        f.availability = avail
        s.add(f); s.commit()
        return ok(f.to_dict(), 201)

@app.route('/api/faculty/<int:fid>', methods=['DELETE'])
def delete_faculty(fid):
    from backend.database.models import Faculty
    with db.get_session() as s:
        f = s.get(Faculty, fid)
        if not f: return err('Not found', 404)
        f.is_active = False; s.commit()
        return ok({'deleted': fid})

# ── Rooms ──────────────────────────────────────────────────────
@app.route('/api/rooms', methods=['GET','POST'])
def rooms():
    from backend.database.models import Room
    if request.method == 'GET':
        with db.get_session() as s:
            return ok([r.to_dict() for r in s.query(Room).filter_by(is_active=True).all()])
    body = request.get_json(silent=True) or {}
    if not body.get('room_number') or not body.get('capacity'): return err('room_number and capacity required')
    with db.get_session() as s:
        r = Room(room_number=body['room_number'], building=body.get('building','Main'),
                 capacity=int(body['capacity']), room_type=body.get('room_type','lecture'),
                 has_projector=body.get('has_projector',True), has_ac=body.get('has_ac',False))
        s.add(r); s.commit(); return ok(r.to_dict(), 201)

@app.route('/api/rooms/<int:rid>', methods=['DELETE'])
def delete_room(rid):
    from backend.database.models import Room
    with db.get_session() as s:
        r = s.get(Room, rid)
        if not r: return err('Not found', 404)
        r.is_active = False; s.commit(); return ok({'deleted': rid})

# ── Subjects ───────────────────────────────────────────────────
@app.route('/api/subjects', methods=['GET','POST'])
def subjects():
    from backend.database.models import Subject
    if request.method == 'GET':
        with db.get_session() as s:
            return ok([s2.to_dict() for s2 in s.query(Subject).filter_by(is_active=True).all()])
    body = request.get_json(silent=True) or {}
    if not body.get('code') or not body.get('name'): return err('code and name required')
    with db.get_session() as s:
        subj = Subject(code=body['code'], name=body['name'], department=body.get('department','CSE'),
                       credit_hours=body.get('credit_hours',3), hours_per_week=body.get('hours_per_week',3),
                       room_type_required=body.get('room_type_required','lecture'),
                       min_room_capacity=body.get('min_room_capacity',30), semester=body.get('semester',1))
        s.add(subj); s.commit(); return ok(subj.to_dict(), 201)

@app.route('/api/subjects/<int:sid>', methods=['DELETE'])
def delete_subject(sid):
    from backend.database.models import Subject
    with db.get_session() as s:
        subj = s.get(Subject, sid)
        if not subj: return err('Not found', 404)
        subj.is_active = False; s.commit(); return ok({'deleted': sid})

# ── Sections ───────────────────────────────────────────────────
@app.route('/api/sections', methods=['GET','POST'])
def sections():
    from backend.database.models import Section
    if request.method == 'GET':
        with db.get_session() as s:
            return ok([sec.to_dict() for sec in s.query(Section).filter_by(is_active=True).all()])
    body = request.get_json(silent=True) or {}
    if not body.get('name'): return err('name required')
    with db.get_session() as s:
        sec = Section(name=body['name'], department=body.get('department','CSE'),
                      semester=body.get('semester',1), strength=body.get('strength',60))
        s.add(sec); s.commit(); return ok(sec.to_dict(), 201)

@app.route('/api/sections/<int:sid>', methods=['DELETE'])
def delete_section(sid):
    from backend.database.models import Section
    with db.get_session() as s:
        sec = s.get(Section, sid)
        if not sec: return err('Not found', 404)
        sec.is_active = False; s.commit(); return ok({'deleted': sid})

# ── Stats ──────────────────────────────────────────────────────
@app.route('/api/stats')
def stats():
    from backend.database.models import Faculty, Room, Subject, Section, ScheduleRun
    with db.get_session() as s:
        runs = s.query(ScheduleRun).filter_by(status='success').all()
        latest = runs[0] if runs else None
        return ok({
            'faculty_count':  s.query(Faculty).filter_by(is_active=True).count(),
            'room_count':     s.query(Room).filter_by(is_active=True).count(),
            'subject_count':  s.query(Subject).filter_by(is_active=True).count(),
            'section_count':  s.query(Section).filter_by(is_active=True).count(),
            'total_runs':     len(runs),
            'latest_run':     latest.to_dict() if latest else None,
            'total_scheduled':sum(r.total_slots for r in runs),
        })

# ── Timetable filtered views ───────────────────────────────────
@app.route('/api/timetable/section/<section_name>')
def section_tt(section_name):
    run_id = request.args.get('run_id', type=int)
    if run_id is None: return err('run_id required')
    return ok(engine.get_timetable_for_section(run_id, section_name))

@app.route('/api/timetable/faculty/<faculty_name>')
def faculty_tt(faculty_name):
    run_id = request.args.get('run_id', type=int)
    if run_id is None: return err('run_id required')
    return ok(engine.get_timetable_for_faculty(run_id, faculty_name))

if __name__ == '__main__':
    print('='*60)
    print('  Smart Classroom & Timetable Scheduler')
    print('  http://localhost:5000')
    print('='*60)
    app.run(host='0.0.0.0', port=5000, debug=True)
