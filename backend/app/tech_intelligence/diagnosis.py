import json
import logging
from typing import Any, Dict

from backend.app.llm.claude_client import ClaudeClient
from backend.app.tech_intelligence.rfc import RFCLookup

logger = logging.getLogger(__name__)


class ErrorDiagnoser:
    """Diagnoses application error traces, maps them to technical RFC guidelines, and outputs fix patches using Claude."""

    def __init__(self):
        self.rfc_lookup = RFCLookup()

    async def diagnose_error(self, error_log: str, stack_trace: str) -> Dict[str, Any]:
        """
        Asynchronously scans error logs and stack traces to identify root causes and generate code patches.
        """
        # Determine if there is a relevant RFC (e.g. JWT error -> RFC 7519, HTTP OAuth error -> RFC 6749)
        rfc_info = ""
        try:
            if "jwt" in error_log.lower() or "token" in error_log.lower():
                rfc = await self.rfc_lookup.fetch_rfc(7519)
                rfc_info = f"Relevant Specification: RFC {rfc['rfc_number']} - {rfc['title']}\nAbstract: {rfc['abstract']}"
            elif "oauth" in error_log.lower() or "authorize" in error_log.lower():
                rfc = await self.rfc_lookup.fetch_rfc(6749)
                rfc_info = f"Relevant Specification: RFC {rfc['rfc_number']} - {rfc['title']}\nAbstract: {rfc['abstract']}"
        except Exception as e:
            logger.warning(f"Error querying RFC details: {e}")

        system_prompt = (
            "You are a principal debugging assistant. Your job is to analyze system error logs and stack traces, "
            "determine root causes (referencing technical standards where applicable), and suggest code patches. "
            "Respond ONLY with a valid JSON object."
        )

        user_prompt = (
            f'Error Log Message: "{error_log}"\n'
            f"Stack Trace:\n{stack_trace}\n\n"
            f"{rfc_info}\n\n"
            "Analyze and output a JSON block matching this schema:\n"
            "{\n"
            '  "root_cause_explanation": "Factual diagnostic analysis of the failure",\n'
            '  "standard_guideline_impact": "Description of how RFC specification rules are violated (if any)",\n'
            '  "recommended_code_patch": "// Diff patch format representing the code fix",\n'
            '  "complexity_impact": "low/medium/high"\n'
            "}"
        )

        try:
            # Import unified async helper inside class context
            from backend.app.graph.nodes import call_claude_async

            res_text = await call_claude_async(system_prompt, user_prompt)

            start = res_text.find("{")
            end = res_text.rfind("}") + 1
            data = json.loads(res_text[start:end])
            return data
        except Exception as e:
            logger.error(f"Claude error diagnostics failed: {e}")
            return {
                "root_cause_explanation": f"Diagnostics failed. Raw error log: {error_log}",
                "standard_guideline_impact": "Unknown",
                "recommended_code_patch": "// No patch generated due to diagnostic API error.",
                "complexity_impact": "low",
            }
