from datetime import datetime
from typing import Any, Dict, List, Optional


class StatuteVersionTracker:
    """Manages statutory revisions, effective timelines, and jurisdiction scopes."""

    def __init__(self):
        # Maps statute_code -> list of version revisions
        self.statutes: Dict[str, List[Dict[str, Any]]] = {}

    def register_version(
        self,
        statute_code: str,
        version_id: str,
        effective_date: str,
        content: str,
        jurisdiction: str = "US Federal",
        author: Optional[str] = None,
    ) -> None:
        """Registers a specific version revision of a statute code."""
        eff_dt = datetime.strptime(effective_date, "%Y-%m-%d")

        version_data = {
            "version_id": version_id,
            "effective_date": eff_dt,
            "content": content,
            "jurisdiction": jurisdiction,
            "author": author or "Legislature",
        }

        if statute_code not in self.statutes:
            self.statutes[statute_code] = []

        self.statutes[statute_code].append(version_data)
        # Keep versions sorted by effective date
        self.statutes[statute_code].sort(key=lambda x: x["effective_date"])

    def get_active_version(
        self, statute_code: str, target_date: Optional[str] = None
    ) -> Optional[Dict[str, Any]]:
        """
        Retrieves the version of a statute that was active on the target_date (defaults to current date).
        """
        if statute_code not in self.statutes or not self.statutes[statute_code]:
            return None

        target_dt = (
            datetime.strptime(target_date, "%Y-%m-%d")
            if target_date
            else datetime.now()
        )

        active_ver = None
        for ver in self.statutes[statute_code]:
            if ver["effective_date"] <= target_dt:
                active_ver = ver
            else:
                break

        return active_ver

    def compare_versions(
        self, statute_code: str, v1_id: str, v2_id: str
    ) -> Dict[str, Any]:
        """
        Compares differences between two registered versions of a statute.
        """
        versions = self.statutes.get(statute_code, [])
        v1 = next((v for v in versions if v["version_id"] == v1_id), None)
        v2 = next((v for v in versions if v["version_id"] == v2_id), None)

        if not v1 or not v2:
            raise ValueError("One or both version IDs not found.")

        # Simple character count and text check diff representation
        c1 = v1["content"]
        c2 = v2["content"]

        return {
            "statute_code": statute_code,
            "v1_id": v1_id,
            "v2_id": v2_id,
            "v1_len": len(c1),
            "v2_len": len(c2),
            "size_diff": len(c2) - len(c1),
            "identical": c1 == c2,
        }

    def filter_by_jurisdiction(self, jurisdiction: str) -> List[Dict[str, Any]]:
        """
        Returns all registered statutes belonging to a specific jurisdiction.
        """
        matched = []
        for code, versions in self.statutes.items():
            for ver in versions:
                if ver["jurisdiction"].lower() == jurisdiction.lower():
                    matched.append(
                        {
                            "statute_code": code,
                            "version_id": ver["version_id"],
                            "effective_date": ver["effective_date"].strftime(
                                "%Y-%m-%d"
                            ),
                            "jurisdiction": ver["jurisdiction"],
                        }
                    )
        return matched
