import logging
import os
from typing import Any, Dict, List, Optional

import httpx

from backend.app.llm.output_parser import AnswerSynthesisStructured, OutputParser
from backend.app.llm.prompts import (
    ANSWER_SYNTHESIS_SYSTEM_PROMPT,
    ANSWER_SYNTHESIS_USER_TEMPLATE,
)

logger = logging.getLogger(__name__)


class ClaudeClient:
    """Production integration client utilizing model 'claude-sonnet-4-20250514' for legal reasoning."""

    def __init__(self, model_name: str = "claude-sonnet-4-20250514"):
        self.model_name = model_name
        self.api_key = os.getenv("ANTHROPIC_API_KEY", "")

    async def generate_answer(
        self, query: str, documents: List[Dict[str, Any]], technical_mode: bool = False
    ) -> AnswerSynthesisStructured:
        """
        Asynchronously formats prompt, calls Claude Sonnet 4, and parses the structured response.
        """
        # Format the context block
        context_str = ""
        for idx, doc in enumerate(documents):
            source_title = doc.get("metadata", {}).get("title", "Document Segment")
            context_str += f"[Source {idx + 1} - {source_title}]:\n{doc['content']}\n\n"

        # Format user prompt
        user_prompt = ANSWER_SYNTHESIS_USER_TEMPLATE.format(
            context=context_str,
            query=query,
            technical_mode="True" if technical_mode else "False",
        )

        if not self.api_key or self.api_key == "your_anthropic_api_key_here":
            logger.warning(
                "No valid ANTHROPIC_API_KEY. Returning fallback mock structured response."
            )
            return AnswerSynthesisStructured(
                answer_text="Mock legal answer based on local context assets.",
                citations=[1] if documents else [],
                confidence_score=0.85 if documents else 0.0,
                legal_disclaimer="Disclaimer: This is an AI-generated mock response. No API key detected.",
                technical_explanation=(
                    "Technical explanation mode is active: logical analysis fallback completed."
                    if technical_mode
                    else None
                ),
            )

        try:
            async with httpx.AsyncClient(timeout=30.0) as client:
                response = await client.post(
                    "https://api.anthropic.com/v1/messages",
                    headers={
                        "x-api-key": self.api_key,
                        "anthropic-version": "2023-06-01",
                        "content-type": "application/json",
                    },
                    json={
                        "model": self.model_name,
                        "max_tokens": 2000,
                        "temperature": 0.0,
                        "system": ANSWER_SYNTHESIS_SYSTEM_PROMPT,
                        "messages": [{"role": "user", "content": user_prompt}],
                    },
                )

                if response.status_code == 200:
                    res_json = response.json()
                    raw_text = res_json["content"][0]["text"]
                    return OutputParser.parse_answer(raw_text)
                else:
                    logger.error(
                        f"Claude API request failed: {response.status_code} - {response.text}"
                    )
                    raise RuntimeError(
                        f"Claude API failed with status code {response.status_code}"
                    )

        except Exception as e:
            logger.error(f"Error during Claude generation: {e}")
            # Fallback parsing
            return OutputParser.parse_answer(
                f"Error communicating with Claude API: {e}"
            )
