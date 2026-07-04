"""
Scheduling Engine — Orchestrator
---------------------------------
Combines:
  1. Graph Coloring (DSatur) for initial slot assignment
  2. CSP Backtracking for room-specific assignment & hard constraints

Pipeline:
  load data → build conflict graph → DSatur color → CSP assign rooms
  → persist to DB → return JSON report
"""

import json
import time
from datetime import datetime
from typing import Any, Dict, List, Optional, Tuple

from backend.database.models import (DatabaseManager, Faculty, Room, ScheduleRun,
                                     Section, Subject, TimetableEntry)
from backend.scheduler.csp_solver import Assignment, TimeSlot, TimetableCSP
from backend.scheduler.graph_coloring import CourseNode, SchedulingGraph

# ─────────────────────────────────────────────────────────────────────────────
# Period time labels (for display)
# ─────────────────────────────────────────────────────────────────────────────
PERIOD_LABELS = {
    1: "08:00 – 09:00",
    2: "09:00 – 10:00",
    3: "10:00 – 11:00",
    4: "11:00 – 12:00",
    5: "13:00 – 14:00",
    6: "14:00 – 15:00",
    7: "15:00 – 16:00",
    8: "16:00 – 17:00",
}

DAYS = ["Monday", "Tuesday", "Wednesday", "Thursday", "Friday"]


# ─────────────────────────────────────────────────────────────────────────────
# Helper: build time-slot domain for a course
# ─────────────────────────────────────────────────────────────────────────────

def _build_slots(rooms: List[Room], faculty: Faculty,
                 subject: Subject) -> List[TimeSlot]:
    """
    Return all valid (day, period, room) slots for a given (faculty, subject).
    Filters:
      - Room type matches subject requirement
      - Room capacity ≥ subject min capacity
      - Faculty is available on that day/period
    """
    avail = faculty.availability  # {day: [periods]}
    compatible_rooms = [
        r for r in rooms
        if r.room_type == subject.room_type_required
        and r.capacity >= subject.min_room_capacity
        and r.is_active
    ]
    slots = []
    for day_idx, day in enumerate(DAYS):
        periods = avail.get(day, [])
        for period in periods:
            for room in compatible_rooms:
                slots.append(TimeSlot(day_idx, period, room.id))
    return slots


# ─────────────────────────────────────────────────────────────────────────────
# Scheduling Engine
# ─────────────────────────────────────────────────────────────────────────────

class SchedulingEngine:

    def __init__(self, db_manager: DatabaseManager):
        self.db = db_manager

    # ------------------------------------------------------------------ #
    # Public API                                                            #
    # ------------------------------------------------------------------ #

    def generate_timetable(self, label: str = "Auto Schedule") -> Dict[str, Any]:
        """
        Full pipeline: load → graph color → CSP solve → persist → report.
        Returns a result dict with status, stats, and timetable entries.
        """
        start_ms = time.time()

        with self.db.get_session() as session:
            run = ScheduleRun(label=label, status="pending",
                              created_at=datetime.utcnow())
            session.add(run)
            session.flush()
            run_id = run.id

            try:
                result = self._run_pipeline(session, run_id, label)
                run.status = "success"
                run.total_slots = result["total_slots"]
                run.conflicts_resolved = result["conflicts_resolved"]
                run.chromatic_number = result["chromatic_number"]
                run.duration_ms = int((time.time() - start_ms) * 1000)
                session.commit()
                result["run_id"] = run_id
                result["duration_ms"] = run.duration_ms
                return result
            except Exception as exc:
                run.status = "failed"
                run.error_message = str(exc)
                session.commit()
                raise

    # ------------------------------------------------------------------ #
    # Pipeline Steps                                                        #
    # ------------------------------------------------------------------ #

    def _run_pipeline(self, session, run_id: int,
                      label: str) -> Dict[str, Any]:

        # Step 1: Load active data
        faculties = session.query(Faculty).filter_by(is_active=True).all()
        rooms     = session.query(Room).filter_by(is_active=True).all()
        subjects  = session.query(Subject).filter_by(is_active=True).all()
        sections  = session.query(Section).filter_by(is_active=True).all()

        # Step 2: Build course-load list
        # For simplicity: each (section, subject, faculty) pair that makes
        # sense based on department + semester alignment.
        course_list = self._build_course_list(faculties, subjects, sections)

        # Step 3: Graph Coloring (DSatur)
        graph, node_map = self._graph_color_phase(course_list)
        chromatic = graph.chromatic_number_estimate()
        conflicts_in_graph = len(graph.get_conflicts())

        # Step 4: CSP for room assignment
        csp = TimetableCSP()
        for node_id, (subj, fac, sec) in node_map.items():
            slots = _build_slots(rooms, fac, subj)
            if slots:
                csp.add_course(node_id, fac.id, sec.id, subj.id, slots)

        assignments: Optional[List[Assignment]] = csp.solve()

        if assignments is None:
            raise RuntimeError(
                "CSP could not find a valid schedule with current constraints. "
                "Consider relaxing availability or adding more rooms."
            )

        # Step 5: Persist to DB
        entries_data = []
        for asgn in assignments:
            node = graph.nodes[asgn.course_id]
            entry = TimetableEntry(
                run_id     = run_id,
                faculty_id = asgn.faculty_id,
                room_id    = asgn.slot.room_id,
                subject_id = asgn.subject_id,
                section_id = asgn.section_id,
                day        = asgn.slot.day,
                period     = asgn.slot.period,
                time_label = PERIOD_LABELS.get(asgn.slot.period, ""),
                color_slot = node.color,
            )
            session.add(entry)
            session.flush()
            entries_data.append(entry.to_dict())

        return {
            "status": "success",
            "label": label,
            "total_slots": len(assignments),
            "conflicts_resolved": conflicts_in_graph,
            "chromatic_number": chromatic,
            "entries": entries_data,
        }

    def _build_course_list(self, faculties, subjects, sections):
        """
        Create (subject, faculty, section) triplets representing
        classes that need to be scheduled.
        Faculty assignment: match by department; cycle if needed.
        """
        dept_faculty: Dict[str, List] = {}
        for f in faculties:
            dept_faculty.setdefault(f.department, []).append(f)

        courses = []
        for sec in sections:
            dept_subjs = [s for s in subjects
                          if s.department == sec.department
                          and s.semester == sec.semester]
            dept_fac   = dept_faculty.get(sec.department, faculties)
            for idx, subj in enumerate(dept_subjs):
                fac = dept_fac[idx % len(dept_fac)]
                # Each subject may need multiple periods/week
                for _ in range(subj.hours_per_week):
                    courses.append((subj, fac, sec))
        return courses

    def _graph_color_phase(self, course_list) -> Tuple[SchedulingGraph, Dict]:
        graph = SchedulingGraph()
        node_map: Dict[int, Tuple] = {}

        for idx, (subj, fac, sec) in enumerate(course_list):
            node = CourseNode(
                node_id    = idx,
                subject_id = subj.id,
                faculty_id = fac.id,
                section_id = sec.id,
                room_type  = subj.room_type_required,
            )
            graph.add_node(node)
            node_map[idx] = (subj, fac, sec)

        graph.build_conflict_edges()
        graph.dsatur_color(max_slots=50)
        return graph, node_map

    # ------------------------------------------------------------------ #
    # Query helpers                                                         #
    # ------------------------------------------------------------------ #

    def get_timetable_for_section(self, run_id: int,
                                   section_name: str) -> List[Dict]:
        with self.db.get_session() as session:
            section = session.query(Section)\
                .filter_by(name=section_name).first()
            if not section:
                return []
            entries = session.query(TimetableEntry)\
                .filter_by(run_id=run_id, section_id=section.id).all()
            return [e.to_dict() for e in entries]

    def get_timetable_for_faculty(self, run_id: int,
                                   faculty_name: str) -> List[Dict]:
        with self.db.get_session() as session:
            fac = session.query(Faculty)\
                .filter_by(name=faculty_name).first()
            if not fac:
                return []
            entries = session.query(TimetableEntry)\
                .filter_by(run_id=run_id, faculty_id=fac.id).all()
            return [e.to_dict() for e in entries]

    def get_all_runs(self) -> List[Dict]:
        with self.db.get_session() as session:
            runs = session.query(ScheduleRun)\
                .order_by(ScheduleRun.created_at.desc()).all()
            return [r.to_dict() for r in runs]
