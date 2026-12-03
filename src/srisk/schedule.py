"""Schedule model: activities with three-point durations and finish-to-start logic."""

from __future__ import annotations

import json
from dataclasses import dataclass, replace
from pathlib import Path

import networkx as nx


@dataclass(frozen=True)
class Activity:
    id: str
    name: str
    optimistic: float
    most_likely: float
    pessimistic: float
    predecessors: tuple[str, ...] = ()

    def __post_init__(self) -> None:
        if self.optimistic < 0:
            raise ValueError(f"{self.id}: durations cannot be negative")
        if not self.optimistic <= self.most_likely <= self.pessimistic:
            raise ValueError(f"{self.id}: need optimistic <= most_likely <= pessimistic")


class Schedule:
    """A validated activity network (finish-to-start, durations in days)."""

    def __init__(self, activities: list[Activity]) -> None:
        ids = [a.id for a in activities]
        if len(set(ids)) != len(ids):
            raise ValueError("Duplicate activity ids")
        known = set(ids)
        graph = nx.DiGraph()
        graph.add_nodes_from(ids)
        for act in activities:
            for pred in act.predecessors:
                if pred not in known:
                    raise ValueError(f"{act.id}: unknown predecessor '{pred}'")
                graph.add_edge(pred, act.id)
        if not nx.is_directed_acyclic_graph(graph):
            raise ValueError("Schedule logic contains a cycle")
        self.activities = {a.id: a for a in activities}
        self.graph = graph
        # Deterministic topological order (ties broken alphabetically).
        self.order = list(nx.lexicographical_topological_sort(graph))

    @classmethod
    def from_dict(cls, data: dict) -> Schedule:
        return cls(
            [
                Activity(
                    id=item["id"],
                    name=item.get("name", item["id"]),
                    optimistic=item["optimistic"],
                    most_likely=item["most_likely"],
                    pessimistic=item["pessimistic"],
                    predecessors=tuple(item.get("predecessors", [])),
                )
                for item in data["activities"]
            ]
        )

    @classmethod
    def from_json(cls, path: str | Path) -> Schedule:
        return cls.from_dict(json.loads(Path(path).read_text()))

    def with_updates(self, updates: dict[str, dict]) -> Schedule:
        """Return a new schedule with revised durations, e.g. from a status update."""
        unknown = set(updates) - set(self.activities)
        if unknown:
            raise ValueError(f"Updates reference unknown activities: {', '.join(sorted(unknown))}")
        revised = [replace(a, **updates.get(a.id, {})) for a in self.activities.values()]
        return Schedule(revised)
