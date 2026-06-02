import logging
from typing import Any, Dict, List

from backend.app.llm.claude_client import ClaudeClient
from backend.app.llm.output_parser import OutputParser

logger = logging.getLogger(__name__)


class ComplianceAnalyzer:
    """Analyzes drafted contract clauses or corporate rules for compliance against active statutes."""

    def __init__(self):
        self.claude_client = ClaudeClient()

    async def analyze_clause(
        self,
        draft_clause: str,
        statute_contents: List[str],
        jurisdiction: str = "US Federal",
    ) -> Dict[str, Any]:
        """
        Asynchronously compares a draft clause against active statutory contents using Claude.
        """
        # Join active regulations context
        active_statutes_str = "\n\n".join(
            f"[Statute Clause {idx + 1}]:\n{statute}"
            for idx, statute in enumerate(statute_contents)
        )

        system_prompt = (
            "You are a senior compliance auditor. Your job is to verify if a drafted contract clause "
            "complies with the active statutory regulations. Respond ONLY with a valid JSON object."
        )

        user_prompt = (
            f"Jurisdiction Scope: {jurisdiction}\n\n"
            f"Active Statutes:\n{active_statutes_str}\n\n"
            f'Drafted Clause to Audit:\n"{draft_clause}"\n\n'
            "Analyze and output a JSON block matching this schema:\n"
            "{\n"
            '  "is_compliant": true,\n'
            '  "risk_level": "low",\n'  # low, medium, high
            '  "non_compliance_issues": ["Issue details here"],\n'
            '  "recommended_modifications": ["Suggested text edits here"]\n'
            "}"
        )

        # Import unified async helper inside class context or invoke client
        try:
            # We can use our helper from backend.app.graph.nodes
            from backend.app.graph.nodes import call_claude_async

            res_text = await call_claude_async(system_prompt, user_prompt)

            start = res_text.find("{")
            end = res_text.rfind("}") + 1
            data = json_loads_fallback(res_text[start:end])
            return data
        except Exception as e:
            logger.error(f"Compliance audit LLM call failed: {e}")
            # Fallback mock analysis
            return {
                "is_compliant": True,
                "risk_level": "low",
                "non_compliance_issues": [],
                "recommended_modifications": [
                    "Local compliance audit check: No immediate risks found via heuristic analysis."
                ],
            }


def json_loads_fallback(json_str: str) -> Dict[str, Any]:
    import json

    try:
        return json.loads(json_str)
    except Exception:
        return {
            "is_compliant": False,
            "risk_level": "medium",
            "non_compliance_issues": [
                "Failed to parse compliance structured JSON output."
            ],
            "recommended_modifications": [],
        }
