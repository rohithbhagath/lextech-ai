import json
from typing import List, Optional

from pydantic import BaseModel, ConfigDict, Field


class AnswerSynthesisStructured(BaseModel):
    """Pydantic structured response model for Claude synthesized answers."""

    answer_text: str = Field(
        ...,
        description="The main answer text containing source citations like [Source 1]",
    )
    citations: List[int] = Field(
        default_factory=list,
        description="List of source document indices cited in the text",
    )
    confidence_score: float = Field(
        ...,
        description="Self-assessed confidence score from 0.0 to 1.0 based on context quality",
    )
    legal_disclaimer: str = Field(
        ..., description="Jurisdiction-specific legal disclaimer statement"
    )
    technical_explanation: Optional[str] = Field(
        default=None,
        description="Detailed technical/logical legal explanation of the statutory details",
    )

    model_config = ConfigDict(from_attributes=True)


class OutputParser:
    """Helper class to parse raw LLM JSON outputs into Pydantic models."""

    @staticmethod
    def parse_answer(raw_text: str) -> AnswerSynthesisStructured:
        """Parses the raw JSON block from Claude into an AnswerSynthesisStructured model."""
        try:
            # Extract JSON block
            start = raw_text.find("{")
            end = raw_text.rfind("}") + 1
            if start == -1 or end == 0:
                raise ValueError("No JSON block found in raw LLM output.")

            json_str = raw_text[start:end]
            data = json.loads(json_str)

            return AnswerSynthesisStructured(**data)
        except Exception as e:
            # Return a fallback model to prevent parsing crashes
            return AnswerSynthesisStructured(
                answer_text=raw_text,
                citations=[],
                confidence_score=0.5,
                legal_disclaimer="Disclaimer: AI-generated response. Context parsing failed. Do not rely on this as legal advice.",
                technical_explanation=f"Fallback active. Parsing error details: {e}",
            )
