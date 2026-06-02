import re
from typing import List


class CodeChunker:
    """Splits code files respecting class and function block boundaries."""

    def __init__(self, language: str = "python"):
        self.language = language.lower()
        # Regex to capture top-level definitions
        if self.language == "python":
            self.pattern = re.compile(r"(?=(?:^|\n)(?:def\s+|class\s+))")
        else:
            # Generic JS/TS or other languages: function, class, or async keywords
            self.pattern = re.compile(r"(?=(?:^|\n)(?:function\s+|class\s+|export\s+))")

    def split_code(self, code: str) -> List[str]:
        splits = self.pattern.split(code)
        return [s.strip() for s in splits if s.strip()]
