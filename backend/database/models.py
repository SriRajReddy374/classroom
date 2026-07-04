"""
Database Layer — SQLite with SQLAlchemy ORM
-------------------------------------------
Tables:
  faculty       — teaching staff profiles & availability masks
  rooms         — classroom inventory with capacity & type
  subjects      — course catalog with credit hours & room requirements
  sections      — student group/class definitions
  timetable_entries — final scheduled slots (output of the engine)
  schedule_runs — metadata for each scheduling run (audit trail)
"""

import json
from datetime import datetime
from typing import Any, Dict, List, Optional

from sqlalchemy import (Boolean, Column, DateTime, ForeignKey, Integer,
                        String, Text, create_engine, text)
from sqlalchemy.orm import DeclarativeBase, Session, relationship, sessionmaker


class Base(DeclarativeBase):
    pass


# ─────────────────────────────────────────────────────────────────────────────
# ORM Models
# ─────────────────────────────────────────────────────────────────────────────

class Faculty(Base):
    __tablename__ = "faculty"

    id          = Column(Integer, primary_key=True, autoincrement=True)
    name        = Column(String(120), nullable=False)
    email       = Column(String(200), unique=True, nullable=False)
    department  = Column(String(100))
    specialization = Column(String(200))
    max_hours_per_week = Column(Integer, default=20)
    # JSON-encoded availability: {"Monday": [1,2,3,4], "Tuesday": [1,2], ...}
    availability_json  = Column(Text, default="{}")
    is_active   = Column(Boolean, default=True)
    created_at  = Column(DateTime, default=datetime.utcnow)

    entries = relationship("TimetableEntry", back_populates="faculty_rel",
                           cascade="all, delete-orphan")

    @property
    def availability(self) -> Dict[str, List[int]]:
        return json.loads(self.availability_json or "{}")

    @availability.setter
    def availability(self, val: Dict[str, List[int]]) -> None:
        self.availability_json = json.dumps(val)

    def to_dict(self) -> Dict:
        return {
            "id": self.id,
            "name": self.name,
            "email": self.email,
            "department": self.department,
            "specialization": self.specialization,
            "max_hours_per_week": self.max_hours_per_week,
            "availability": self.availability,
            "is_active": self.is_active,
        }


class Room(Base):
    __tablename__ = "rooms"

    id          = Column(Integer, primary_key=True, autoincrement=True)
    room_number = Column(String(20), unique=True, nullable=False)
    building    = Column(String(100))
    capacity    = Column(Integer, nullable=False)
    room_type   = Column(String(30), default="lecture")  # lecture/lab/seminar
    has_projector = Column(Boolean, default=True)
    has_ac      = Column(Boolean, default=False)
    is_active   = Column(Boolean, default=True)

    entries = relationship("TimetableEntry", back_populates="room_rel",
                           cascade="all, delete-orphan")

    def to_dict(self) -> Dict:
        return {
            "id": self.id,
            "room_number": self.room_number,
            "building": self.building,
            "capacity": self.capacity,
            "room_type": self.room_type,
            "has_projector": self.has_projector,
            "has_ac": self.has_ac,
            "is_active": self.is_active,
        }


class Subject(Base):
    __tablename__ = "subjects"

    id          = Column(Integer, primary_key=True, autoincrement=True)
    code        = Column(String(20), unique=True, nullable=False)
    name        = Column(String(200), nullable=False)
    department  = Column(String(100))
    credit_hours= Column(Integer, default=3)
    hours_per_week = Column(Integer, default=3)
    room_type_required = Column(String(30), default="lecture")
    min_room_capacity  = Column(Integer, default=30)
    semester    = Column(Integer, default=1)
    is_active   = Column(Boolean, default=True)

    entries = relationship("TimetableEntry", back_populates="subject_rel",
                           cascade="all, delete-orphan")

    def to_dict(self) -> Dict:
        return {
            "id": self.id,
            "code": self.code,
            "name": self.name,
            "department": self.department,
            "credit_hours": self.credit_hours,
            "hours_per_week": self.hours_per_week,
            "room_type_required": self.room_type_required,
            "min_room_capacity": self.min_room_capacity,
            "semester": self.semester,
            "is_active": self.is_active,
        }


class Section(Base):
    __tablename__ = "sections"

    id          = Column(Integer, primary_key=True, autoincrement=True)
    name        = Column(String(50), nullable=False)
    department  = Column(String(100))
    semester    = Column(Integer, default=1)
    strength    = Column(Integer, default=60)   # number of students
    is_active   = Column(Boolean, default=True)

    entries = relationship("TimetableEntry", back_populates="section_rel",
                           cascade="all, delete-orphan")

    def to_dict(self) -> Dict:
        return {
            "id": self.id,
            "name": self.name,
            "department": self.department,
            "semester": self.semester,
            "strength": self.strength,
            "is_active": self.is_active,
        }


class ScheduleRun(Base):
    __tablename__ = "schedule_runs"

    id          = Column(Integer, primary_key=True, autoincrement=True)
    label       = Column(String(200))
    algorithm   = Column(String(50), default="DSatur+CSP")
    status      = Column(String(20), default="pending")  # pending/success/failed
    total_slots = Column(Integer, default=0)
    conflicts_resolved = Column(Integer, default=0)
    chromatic_number   = Column(Integer, default=0)
    duration_ms = Column(Integer, default=0)
    error_message = Column(Text)
    created_at  = Column(DateTime, default=datetime.utcnow)

    entries = relationship("TimetableEntry", back_populates="run_rel",
                           cascade="all, delete-orphan")

    def to_dict(self) -> Dict:
        return {
            "id": self.id,
            "label": self.label,
            "algorithm": self.algorithm,
            "status": self.status,
            "total_slots": self.total_slots,
            "conflicts_resolved": self.conflicts_resolved,
            "chromatic_number": self.chromatic_number,
            "duration_ms": self.duration_ms,
            "created_at": self.created_at.isoformat() if self.created_at else None,
        }


class TimetableEntry(Base):
    __tablename__ = "timetable_entries"

    id         = Column(Integer, primary_key=True, autoincrement=True)
    run_id     = Column(Integer, ForeignKey("schedule_runs.id"), nullable=False)
    faculty_id = Column(Integer, ForeignKey("faculty.id"), nullable=False)
    room_id    = Column(Integer, ForeignKey("rooms.id"), nullable=False)
    subject_id = Column(Integer, ForeignKey("subjects.id"), nullable=False)
    section_id = Column(Integer, ForeignKey("sections.id"), nullable=False)
    day        = Column(String(15), nullable=False)
    period     = Column(Integer, nullable=False)       # 1-8
    time_label = Column(String(30))                    # e.g. "09:00–10:00"
    color_slot = Column(Integer)                       # graph color index

    run_rel     = relationship("ScheduleRun", back_populates="entries")
    faculty_rel = relationship("Faculty", back_populates="entries")
    room_rel    = relationship("Room", back_populates="entries")
    subject_rel = relationship("Subject", back_populates="entries")
    section_rel = relationship("Section", back_populates="entries")

    def to_dict(self) -> Dict:
        return {
            "id": self.id,
            "run_id": self.run_id,
            "day": self.day,
            "period": self.period,
            "time_label": self.time_label,
            "color_slot": self.color_slot,
            "faculty": self.faculty_rel.name if self.faculty_rel else None,
            "room": self.room_rel.room_number if self.room_rel else None,
            "subject": self.subject_rel.name if self.subject_rel else None,
            "subject_code": self.subject_rel.code if self.subject_rel else None,
            "section": self.section_rel.name if self.section_rel else None,
        }


# ─────────────────────────────────────────────────────────────────────────────
# Database Manager
# ─────────────────────────────────────────────────────────────────────────────

class DatabaseManager:
    def __init__(self, db_path: str = "classroom.db"):
        self.engine = create_engine(
            f"sqlite:///{db_path}",
            connect_args={"check_same_thread": False},
        )
        self.SessionLocal = sessionmaker(
            bind=self.engine, autocommit=False, autoflush=False
        )
        Base.metadata.create_all(self.engine)

    def get_session(self) -> Session:
        return self.SessionLocal()

    def seed_sample_data(self) -> None:
        """Insert realistic sample data for demonstration."""
        with self.get_session() as session:
            # Check if already seeded
            if session.query(Faculty).count() > 0:
                return

            ALL_DAYS = ["Monday", "Tuesday", "Wednesday", "Thursday", "Friday"]
            ALL_PERIODS = [1, 2, 3, 4, 5, 6, 7, 8]
            full_avail = {d: ALL_PERIODS for d in ALL_DAYS}

            # ── Faculty ──────────────────────────────────────────────────── #
            faculties = [
                Faculty(name="Dr. Ananya Krishnan",   email="ananya@college.edu",
                        department="CSE", specialization="Algorithms & Data Structures",
                        max_hours_per_week=18, availability_json=json.dumps(full_avail)),
                Faculty(name="Prof. Rajesh Menon",    email="rajesh@college.edu",
                        department="CSE", specialization="Database Systems",
                        max_hours_per_week=16, availability_json=json.dumps(full_avail)),
                Faculty(name="Dr. Priya Nair",        email="priya@college.edu",
                        department="CSE", specialization="Machine Learning",
                        max_hours_per_week=18, availability_json=json.dumps(full_avail)),
                Faculty(name="Prof. Suresh Babu",     email="suresh@college.edu",
                        department="MATH", specialization="Discrete Mathematics",
                        max_hours_per_week=20, availability_json=json.dumps(full_avail)),
                Faculty(name="Dr. Meena Pillai",      email="meena@college.edu",
                        department="PHY", specialization="Engineering Physics",
                        max_hours_per_week=18, availability_json=json.dumps(full_avail)),
                Faculty(name="Prof. Arun Kumar",      email="arun@college.edu",
                        department="CSE", specialization="Operating Systems",
                        max_hours_per_week=16, availability_json=json.dumps(full_avail)),
                Faculty(name="Dr. Lakshmi Devi",      email="lakshmi@college.edu",
                        department="CSE", specialization="Computer Networks",
                        max_hours_per_week=18, availability_json=json.dumps(full_avail)),
                Faculty(name="Prof. Venkat Rao",      email="venkat@college.edu",
                        department="CSE", specialization="Software Engineering",
                        max_hours_per_week=16, availability_json=json.dumps(full_avail)),
            ]
            session.add_all(faculties)
            session.flush()

            # ── Rooms ─────────────────────────────────────────────────────── #
            rooms = [
                Room(room_number="A101", building="Block A", capacity=60,
                     room_type="lecture", has_projector=True, has_ac=True),
                Room(room_number="A102", building="Block A", capacity=60,
                     room_type="lecture", has_projector=True, has_ac=True),
                Room(room_number="A103", building="Block A", capacity=60,
                     room_type="lecture", has_projector=True, has_ac=False),
                Room(room_number="B201", building="Block B", capacity=40,
                     room_type="seminar", has_projector=True, has_ac=True),
                Room(room_number="B202", building="Block B", capacity=40,
                     room_type="seminar", has_projector=True, has_ac=False),
                Room(room_number="C301", building="Block C", capacity=30,
                     room_type="lab", has_projector=False, has_ac=True),
                Room(room_number="C302", building="Block C", capacity=30,
                     room_type="lab", has_projector=False, has_ac=True),
                Room(room_number="D401", building="Block D", capacity=120,
                     room_type="lecture", has_projector=True, has_ac=True),
            ]
            session.add_all(rooms)
            session.flush()

            # ── Subjects ─────────────────────────────────────────────────── #
            subjects = [
                Subject(code="CS301", name="Data Structures & Algorithms",
                        department="CSE", credit_hours=4, hours_per_week=4,
                        room_type_required="lecture", min_room_capacity=60, semester=3),
                Subject(code="CS302", name="Database Management Systems",
                        department="CSE", credit_hours=3, hours_per_week=3,
                        room_type_required="lecture", min_room_capacity=60, semester=3),
                Subject(code="CS303", name="Machine Learning Fundamentals",
                        department="CSE", credit_hours=3, hours_per_week=3,
                        room_type_required="lecture", min_room_capacity=60, semester=5),
                Subject(code="CS304", name="Operating Systems",
                        department="CSE", credit_hours=4, hours_per_week=4,
                        room_type_required="lecture", min_room_capacity=60, semester=4),
                Subject(code="CS305", name="Computer Networks",
                        department="CSE", credit_hours=3, hours_per_week=3,
                        room_type_required="lecture", min_room_capacity=60, semester=5),
                Subject(code="CS306", name="Software Engineering",
                        department="CSE", credit_hours=3, hours_per_week=3,
                        room_type_required="seminar", min_room_capacity=40, semester=4),
                Subject(code="MA301", name="Discrete Mathematics",
                        department="MATH", credit_hours=4, hours_per_week=4,
                        room_type_required="lecture", min_room_capacity=60, semester=3),
                Subject(code="PH301", name="Engineering Physics",
                        department="PHY", credit_hours=3, hours_per_week=3,
                        room_type_required="lecture", min_room_capacity=60, semester=1),
                Subject(code="CS307", name="DBMS Lab",
                        department="CSE", credit_hours=2, hours_per_week=2,
                        room_type_required="lab", min_room_capacity=30, semester=3),
                Subject(code="CS308", name="OS Lab",
                        department="CSE", credit_hours=2, hours_per_week=2,
                        room_type_required="lab", min_room_capacity=30, semester=4),
            ]
            session.add_all(subjects)
            session.flush()

            # ── Sections ─────────────────────────────────────────────────── #
            sections = [
                Section(name="CSE-A Sem3", department="CSE", semester=3, strength=60),
                Section(name="CSE-B Sem3", department="CSE", semester=3, strength=58),
                Section(name="CSE-A Sem4", department="CSE", semester=4, strength=62),
                Section(name="CSE-B Sem4", department="CSE", semester=4, strength=55),
                Section(name="CSE-A Sem5", department="CSE", semester=5, strength=60),
            ]
            session.add_all(sections)
            session.commit()
