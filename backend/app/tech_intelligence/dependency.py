from typing import Dict, List, Set, Tuple

import networkx as nx


class DependencyGraph:
    """Models package, module, or component dependencies as a directed acyclic graph (DAG)."""

    def __init__(self):
        # Directed graph: Component A -> depends on -> Component B
        self.graph = nx.DiGraph()

    def add_dependency(self, component: str, dependency: str) -> None:
        """Adds a dependency relationship (component depends on dependency)."""
        self.graph.add_edge(component, dependency)

    def detect_cycles(self) -> List[List[str]]:
        """
        Scans the dependency network for cyclic import issues.
        Returns a list of cycles found.
        """
        try:
            cycles = list(nx.simple_cycles(self.graph))
            return cycles
        except Exception:
            return []

    def resolve_install_order(self) -> List[str]:
        """
        Performs topological sort to compute a safe component build/install order.
        Raises ValueError if cyclic dependencies prevent resolution.
        """
        try:
            # nx.topological_sort returns ordering starting with nodes having no incoming edges (dependencies)
            # Since edges go Component -> Dependency, we reverse order to install dependencies first
            order = list(nx.topological_sort(self.graph))
            return list(reversed(order))
        except nx.NetworkXUnfeasible:
            raise ValueError(
                "Cyclic dependencies detected; cannot resolve install order."
            )

    def calculate_blast_radius(self, vulnerable_component: str) -> Set[str]:
        """
        Calculates all upstream components impacted by a security vulnerability in a base dependency.
        Returns the set of ancestor components.
        """
        if not self.graph.has_node(vulnerable_component):
            return set()

        # nx.ancestors returns all nodes that have a directed path to vulnerable_component
        # i.e., components that directly or indirectly depend on vulnerable_component
        return nx.ancestors(self.graph, vulnerable_component)

    def get_dependency_tree(self, component: str) -> List[Tuple[str, str]]:
        """
        Returns a list of dependency edge tuples (Parent -> Child) reachable from this component.
        """
        if not self.graph.has_node(component):
            return []

        # nx.descendants returns all dependencies
        descendants = nx.descendants(self.graph, component)

        edges = []
        for node in descendants:
            # Add edges between reachable nodes
            for target in self.graph.successors(node):
                edges.append((node, target))
            if self.graph.has_edge(component, node):
                edges.append((component, node))

        return list(set(edges))
