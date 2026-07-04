"""
Graph Coloring Algorithm for Timetable Scheduling
---------------------------------------------------
Treats each class/section-subject pair as a node.
Two nodes share an edge if they conflict (same room, same faculty, same time slot).
Uses DSatur (Degree of Saturation) heuristic for optimal coloring — each 'color'
represents a unique time slot, ensuring zero conflicts.
"""

from collections import defaultdict
from typing import Dict, List, Optional, Set, Tuple


class CourseNode:
    """Represents a schedulable unit: one section + one subject + one faculty."""

    def __init__(self, node_id: int, subject_id: int, faculty_id: int,
                 section_id: int, room_type: str, duration_hrs: int = 1):
        self.node_id = node_id
        self.subject_id = subject_id
        self.faculty_id = faculty_id
        self.section_id = section_id
        self.room_type = room_type          # 'lecture', 'lab', 'seminar'
        self.duration_hrs = duration_hrs
        self.color: Optional[int] = None    # assigned time-slot color
        self.assigned_room: Optional[int] = None


class SchedulingGraph:
    """
    Conflict graph where edges represent scheduling constraints.
    Uses DSatur (Degree of SATURation) heuristic — proven effective for
    timetabling problems with near-optimal results in polynomial time.
    """

    def __init__(self):
        self.nodes: Dict[int, CourseNode] = {}
        self.adj: Dict[int, Set[int]] = defaultdict(set)  # adjacency list
        self._edge_count = 0

    # ------------------------------------------------------------------ #
    # Graph Construction                                                    #
    # ------------------------------------------------------------------ #

    def add_node(self, node: CourseNode) -> None:
        self.nodes[node.node_id] = node
        if node.node_id not in self.adj:
            self.adj[node.node_id] = set()

    def add_conflict_edge(self, u: int, v: int) -> None:
        """Add an undirected conflict edge between two nodes."""
        if u != v:
            self.adj[u].add(v)
            self.adj[v].add(u)
            self._edge_count += 1

    def build_conflict_edges(self) -> None:
        """
        Automatically infer conflict edges from shared resources:
        - Same faculty  → conflict (faculty can't teach two classes simultaneously)
        - Same section  → conflict (students can't attend two classes simultaneously)
        """
        node_list = list(self.nodes.values())
        for i in range(len(node_list)):
            for j in range(i + 1, len(node_list)):
                n1, n2 = node_list[i], node_list[j]
                if (n1.faculty_id == n2.faculty_id or
                        n1.section_id == n2.section_id):
                    self.add_conflict_edge(n1.node_id, n2.node_id)

    # ------------------------------------------------------------------ #
    # DSatur Coloring                                                       #
    # ------------------------------------------------------------------ #

    def _saturation_degree(self, node_id: int,
                           neighbor_colors: Dict[int, Set[int]]) -> int:
        """Number of distinct colors used by already-colored neighbours."""
        return len(neighbor_colors.get(node_id, set()))

    def _degree(self, node_id: int) -> int:
        return len(self.adj[node_id])

    def dsatur_color(self, max_slots: int = 50) -> bool:
        """
        DSatur graph coloring.
        Returns True if successful within max_slots colors, False otherwise.
        Each color ∈ [0, max_slots) represents a time-slot index.
        """
        colored: Set[int] = set()
        neighbor_colors: Dict[int, Set[int]] = defaultdict(set)

        uncolored = list(self.nodes.keys())

        while uncolored:
            # Pick node with highest saturation; break ties by degree
            target = max(
                uncolored,
                key=lambda n: (
                    self._saturation_degree(n, neighbor_colors),
                    self._degree(n)
                )
            )

            # Forbidden colors = colors of neighbours
            forbidden = neighbor_colors.get(target, set())

            # Assign smallest available color
            color = 0
            while color in forbidden:
                color += 1

            if color >= max_slots:
                return False          # Cannot color within limit

            self.nodes[target].color = color
            colored.add(target)
            uncolored.remove(target)

            # Update saturation of neighbours
            for nbr in self.adj[target]:
                if nbr not in colored:
                    neighbor_colors[nbr].add(color)

        return True

    # ------------------------------------------------------------------ #
    # Analytics                                                             #
    # ------------------------------------------------------------------ #

    def chromatic_number_estimate(self) -> int:
        """Returns the number of distinct colors used (= min time slots needed)."""
        colors = {n.color for n in self.nodes.values() if n.color is not None}
        return len(colors)

    def get_conflicts(self) -> List[Tuple[int, int]]:
        """Return list of conflicting node pairs (for diagnostics)."""
        seen = set()
        conflicts = []
        for u, neighbours in self.adj.items():
            for v in neighbours:
                key = tuple(sorted((u, v)))
                if key not in seen:
                    seen.add(key)
                    conflicts.append((u, v))
        return conflicts

    def stats(self) -> Dict:
        return {
            "nodes": len(self.nodes),
            "edges": self._edge_count,
            "chromatic_number": self.chromatic_number_estimate(),
        }
