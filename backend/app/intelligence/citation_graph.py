from typing import Any, Dict, List, Set

import networkx as nx


class CitationGraph:
    """Models directed citation graphs for case law authority calculations and dependency tracking."""

    def __init__(self):
        # Directed graph: Case A -> cites -> Case B
        self.graph = nx.DiGraph()

    def add_case(
        self,
        case_id: str,
        title: str,
        status: str = "active",
        jurisdiction: str = "US Federal",
    ) -> None:
        """Adds a case node to the graph with metadata."""
        self.graph.add_node(
            case_id,
            title=title,
            status=status.lower(),  # active, overruled
            jurisdiction=jurisdiction,
        )

    def add_citation(self, source_id: str, cited_id: str) -> None:
        """Adds a citation edge indicating source_id cites cited_id."""
        if not self.graph.has_node(source_id):
            self.add_case(source_id, f"Case {source_id}")
        if not self.graph.has_node(cited_id):
            self.add_case(cited_id, f"Case {cited_id}")

        self.graph.add_edge(source_id, cited_id)

    def detect_overruled_precedents(self, case_id: str) -> List[Dict[str, Any]]:
        """
        Traverses downstream citations to see if this case directly or
        indirectly relies on any overruled precedents.
        """
        if not self.graph.has_node(case_id):
            return []

        # Find all nodes reachable from case_id (its citations)
        citations = nx.descendants(self.graph, case_id)

        warnings = []
        # Check direct citations first
        direct_citations = list(self.graph.successors(case_id))

        for cited in citations:
            status = self.graph.nodes[cited].get("status", "active")
            if status == "overruled":
                path_to_overruled = nx.shortest_path(
                    self.graph, source=case_id, target=cited
                )
                warnings.append(
                    {
                        "cited_case_id": cited,
                        "title": self.graph.nodes[cited].get("title"),
                        "is_direct": cited in direct_citations,
                        "dependency_path": path_to_overruled,
                        "message": f"Relies on overruled precedent '{self.graph.nodes[cited].get('title')}' via path {path_to_overruled}",
                    }
                )
        return warnings

    def get_authority_scores(self) -> Dict[str, float]:
        """
        Computes PageRank authority score for all cases in the graph.
        Higher score represents a highly-cited authority case.
        """
        if self.graph.number_of_nodes() == 0:
            return {}
        try:
            # PageRank calculation
            return nx.pagerank(self.graph, alpha=0.85)
        except Exception:
            # Fallback if graph is empty or disconnected in calculation exceptions
            return {
                node: 1.0 / self.graph.number_of_nodes() for node in self.graph.nodes
            }

    def search_precedents(self, query_id: str) -> List[Dict[str, Any]]:
        """
        Retrieves cases related to query_id by analyzing common citation patterns (bibliographic coupling).
        """
        if not self.graph.has_node(query_id):
            return []

        # Find overlapping descendants (cited cases)
        query_citations = set(self.graph.successors(query_id))
        related_cases = []

        for other_node in self.graph.nodes:
            if other_node == query_id:
                continue

            other_citations = set(self.graph.successors(other_node))
            common_citations = query_citations.intersection(other_citations)

            if common_citations:
                # Calculate Jaccard similarity of citation overlap
                union = query_citations.union(other_citations)
                score = len(common_citations) / len(union) if union else 0.0
                related_cases.append(
                    {
                        "case_id": other_node,
                        "title": self.graph.nodes[other_node].get("title"),
                        "score": score,
                        "common_citations_count": len(common_citations),
                    }
                )

        related_cases.sort(key=lambda x: x["score"], reverse=True)
        return related_cases
