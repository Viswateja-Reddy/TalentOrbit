"""Directed Acyclic Graph (DAG) utilities for deterministic prerequisite-aware ordering."""

import heapq


class PrerequisiteGraphError(ValueError):
    """Raised when a prerequisite graph contains a cycle or invalid dependency."""


def topological_sort_with_priority(
    nodes: list[str],
    dependencies: dict[str, list[str]],
    priorities: dict[str, float] | None = None,
) -> list[str]:
    """Return a deterministic topological ordering honoring prerequisites and priority weights.

    - ``dependencies[node]`` lists prerequisite nodes that must appear BEFORE ``node``.
    - Higher priority score runs earlier among simultaneously unlocked nodes.
    - Ties break alphabetically by node ID for determinism.
    - Raises ``PrerequisiteGraphError`` on circular or missing dependencies inside ``nodes``.
    """
    node_set = set(nodes)
    if len(node_set) != len(nodes):
        seen: set[str] = set()
        unique_nodes = []
        for n in nodes:
            if n not in seen:
                seen.add(n)
                unique_nodes.append(n)
        nodes = unique_nodes

    prio = priorities or {}
    in_degree: dict[str, int] = {n: 0 for n in node_set}
    dependents: dict[str, list[str]] = {n: [] for n in node_set}

    for node in node_set:
        seen_deps: set[str] = set()
        for dep in dependencies.get(node, []):
            if dep == node:
                raise PrerequisiteGraphError(f"Self-dependency detected on '{node}'.")
            if dep not in node_set:
                # Prerequisite already satisfied or outside selected scope
                continue
            if dep in seen_deps:
                continue
            seen_deps.add(dep)
            in_degree[node] += 1
            dependents[dep].append(node)

    # Min-heap on (-priority, node_id) so highest priority pops first deterministically
    heap: list[tuple[float, str]] = [
        (-float(prio.get(n, 0.0)), n) for n in node_set if in_degree[n] == 0
    ]
    heapq.heapify(heap)

    ordered: list[str] = []
    while heap:
        _, current = heapq.heappop(heap)
        ordered.append(current)
        for nxt in dependents[current]:
            in_degree[nxt] -= 1
            if in_degree[nxt] == 0:
                heapq.heappush(heap, (-float(prio.get(nxt, 0.0)), nxt))

    if len(ordered) != len(node_set):
        remaining = sorted(node_set - set(ordered))
        raise PrerequisiteGraphError(
            f"Circular prerequisite dependency detected involving: {', '.join(remaining[:5])}."
        )

    return ordered


def validate_no_missing_dependencies(
    nodes: list[str],
    dependencies: dict[str, list[str]],
    known_external: set[str] | None = None,
) -> list[str]:
    """Return any referenced prerequisite IDs that are neither in ``nodes`` nor ``known_external``."""
    valid = set(nodes) | set(known_external or set())
    missing: list[str] = []
    for node in nodes:
        for dep in dependencies.get(node, []):
            if dep not in valid:
                missing.append(f"{node} -> {dep}")
    return missing
