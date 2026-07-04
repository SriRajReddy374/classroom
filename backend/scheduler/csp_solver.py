"""
Constraint Satisfaction Problem (CSP) Engine for Timetable Scheduling
----------------------------------------------------------------------
Uses Arc-Consistency (AC-3) + Backtracking with:
  - Minimum Remaining Values (MRV) heuristic
  - Least Constraining Value (LCV) ordering
  - Forward Checking for early failure detection

This ensures a provably conflict-free schedule or reports infeasibility.
"""

from typing import Any, Dict, List, Optional, Set, Tuple


# -------------------------------------------------------------------------
# Domain / Variable Types
# -------------------------------------------------------------------------

class TimeSlot:
    DAYS = ["Monday", "Tuesday", "Wednesday", "Thursday", "Friday"]
    PERIODS = list(range(1, 9))       # 8 periods per day

    def __init__(self, day_idx: int, period: int, room_id: int):
        self.day_idx = day_idx        # 0 = Monday … 4 = Friday
        self.period = period          # 1-indexed
        self.room_id = room_id

    @property
    def day(self) -> str:
        return self.DAYS[self.day_idx]

    def __repr__(self):
        return f"<{self.day} P{self.period} R{self.room_id}>"

    def __eq__(self, other):
        return (isinstance(other, TimeSlot) and
                self.day_idx == other.day_idx and
                self.period == other.period and
                self.room_id == other.room_id)

    def __hash__(self):
        return hash((self.day_idx, self.period, self.room_id))


class Assignment:
    """One scheduled class: course + faculty + slot."""

    def __init__(self, course_id: int, faculty_id: int, section_id: int,
                 subject_id: int, slot: TimeSlot):
        self.course_id = course_id
        self.faculty_id = faculty_id
        self.section_id = section_id
        self.subject_id = subject_id
        self.slot = slot

    def conflicts_with(self, other: "Assignment") -> bool:
        """
        Returns True if assigning both at the same time would violate a constraint.
        Constraints checked:
          1. Same room at same time
          2. Same faculty at same time
          3. Same section at same time
        """
        if (self.slot.day_idx != other.slot.day_idx or
                self.slot.period != other.slot.period):
            return False  # Different times → no conflict

        if self.slot.room_id == other.slot.room_id:
            return True   # Room double-booked
        if self.faculty_id == other.faculty_id:
            return True   # Faculty double-booked
        if self.section_id == other.section_id:
            return True   # Section double-booked

        return False


# -------------------------------------------------------------------------
# CSP Solver
# -------------------------------------------------------------------------

class TimetableCSP:
    """
    CSP where each variable is a (course, faculty, section, subject) tuple
    and its domain is a list of valid TimeSlot options.
    """

    def __init__(self):
        self.variables: List[Dict] = []              # list of course dicts
        self.domains: Dict[int, List[TimeSlot]] = {} # var_index → valid slots
        self.solution: Optional[List[Assignment]] = None

    def add_course(self, course_id: int, faculty_id: int, section_id: int,
                   subject_id: int, available_slots: List[TimeSlot]) -> None:
        idx = len(self.variables)
        self.variables.append({
            "idx": idx,
            "course_id": course_id,
            "faculty_id": faculty_id,
            "section_id": section_id,
            "subject_id": subject_id,
        })
        self.domains[idx] = list(available_slots)

    # ------------------------------------------------------------------ #
    # AC-3 Arc Consistency                                                  #
    # ------------------------------------------------------------------ #

    def _arcs(self) -> List[Tuple[int, int]]:
        arcs = []
        for i in range(len(self.variables)):
            for j in range(len(self.variables)):
                if i != j:
                    arcs.append((i, j))
        return arcs

    def _revise(self, xi: int, xj: int) -> bool:
        """
        Remove from domain[xi] any slot for which there's no consistent
        slot in domain[xj].
        """
        revised = False
        var_i = self.variables[xi]
        var_j = self.variables[xj]

        to_remove = []
        for slot_i in self.domains[xi]:
            # Build a dummy assignment to check conflicts
            dummy_i = Assignment(
                var_i["course_id"], var_i["faculty_id"],
                var_i["section_id"], var_i["subject_id"], slot_i
            )
            consistent = False
            for slot_j in self.domains[xj]:
                dummy_j = Assignment(
                    var_j["course_id"], var_j["faculty_id"],
                    var_j["section_id"], var_j["subject_id"], slot_j
                )
                if not dummy_i.conflicts_with(dummy_j):
                    consistent = True
                    break
            if not consistent:
                to_remove.append(slot_i)
                revised = True

        for s in to_remove:
            self.domains[xi].remove(s)

        return revised

    def ac3(self) -> bool:
        """Run AC-3.  Returns False if any domain becomes empty."""
        queue = self._arcs()
        while queue:
            (xi, xj) = queue.pop(0)
            if self._revise(xi, xj):
                if not self.domains[xi]:
                    return False
                # Re-add arcs pointing INTO xi (excluding xj)
                for xk in range(len(self.variables)):
                    if xk != xi and xk != xj:
                        queue.append((xk, xi))
        return True

    # ------------------------------------------------------------------ #
    # Backtracking Search                                                   #
    # ------------------------------------------------------------------ #

    def _select_unassigned(self, assigned: Dict[int, TimeSlot]) -> Optional[int]:
        """MRV: choose variable with fewest remaining domain values."""
        unassigned = [i for i in range(len(self.variables)) if i not in assigned]
        if not unassigned:
            return None
        return min(unassigned, key=lambda i: len(self.domains[i]))

    def _order_domain(self, var_idx: int, assigned: Dict[int, TimeSlot],
                      domains_copy: Dict[int, List[TimeSlot]]) -> List[TimeSlot]:
        """LCV: order values by least-constraining first."""
        def count_conflicts(slot: TimeSlot) -> int:
            dummy = Assignment(
                self.variables[var_idx]["course_id"],
                self.variables[var_idx]["faculty_id"],
                self.variables[var_idx]["section_id"],
                self.variables[var_idx]["subject_id"],
                slot
            )
            count = 0
            for other_idx, other_slot_list in domains_copy.items():
                if other_idx in assigned or other_idx == var_idx:
                    continue
                other_var = self.variables[other_idx]
                for s in other_slot_list:
                    other = Assignment(
                        other_var["course_id"], other_var["faculty_id"],
                        other_var["section_id"], other_var["subject_id"], s
                    )
                    if dummy.conflicts_with(other):
                        count += 1
            return count

        return sorted(domains_copy[var_idx], key=count_conflicts)

    def _forward_check(self, var_idx: int, slot: TimeSlot,
                       domains_copy: Dict[int, List[TimeSlot]],
                       assigned: Dict[int, TimeSlot]) -> bool:
        """
        After assigning slot to var_idx, remove inconsistent values
        from unassigned neighbours' domains.  Returns False on wipe-out.
        """
        dummy = Assignment(
            self.variables[var_idx]["course_id"],
            self.variables[var_idx]["faculty_id"],
            self.variables[var_idx]["section_id"],
            self.variables[var_idx]["subject_id"],
            slot
        )
        for other_idx, slot_list in domains_copy.items():
            if other_idx in assigned or other_idx == var_idx:
                continue
            other_var = self.variables[other_idx]
            pruned = [
                s for s in slot_list
                if not dummy.conflicts_with(
                    Assignment(
                        other_var["course_id"], other_var["faculty_id"],
                        other_var["section_id"], other_var["subject_id"], s
                    )
                )
            ]
            if not pruned:
                return False       # Domain wipe-out → prune this branch
            domains_copy[other_idx] = pruned
        return True

    def _backtrack(self, assigned: Dict[int, TimeSlot],
                   domains_copy: Dict[int, List[TimeSlot]]) -> bool:
        if len(assigned) == len(self.variables):
            return True  # All variables assigned

        var_idx = self._select_unassigned(assigned)
        if var_idx is None:
            return True

        for slot in self._order_domain(var_idx, assigned, domains_copy):
            # Tentative assignment
            assigned[var_idx] = slot
            new_domains = {k: list(v) for k, v in domains_copy.items()}

            if self._forward_check(var_idx, slot, new_domains, assigned):
                if self._backtrack(assigned, new_domains):
                    return True

            del assigned[var_idx]   # Undo

        return False   # No valid assignment found → backtrack

    # ------------------------------------------------------------------ #
    # Public Solve Interface                                                #
    # ------------------------------------------------------------------ #

    def solve(self) -> Optional[List[Assignment]]:
        """
        Run AC-3 preprocessing then backtracking CSP solve.
        Returns a list of Assignments or None if unsatisfiable.
        """
        if not self.ac3():
            return None  # Immediately infeasible after arc consistency

        domains_copy = {k: list(v) for k, v in self.domains.items()}
        assigned: Dict[int, TimeSlot] = {}

        if not self._backtrack(assigned, domains_copy):
            return None

        assignments = []
        for idx, slot in assigned.items():
            var = self.variables[idx]
            assignments.append(Assignment(
                var["course_id"], var["faculty_id"],
                var["section_id"], var["subject_id"], slot
            ))

        self.solution = assignments
        return assignments
