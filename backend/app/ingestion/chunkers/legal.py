import re
from typing import Any, Dict, List


class LegalChunker:
    """Splits legal text dynamically based on Section, Article, and Clause numbering."""

    def __init__(self, max_tokens: int = 1000):
        self.max_tokens = max_tokens
        # Match "Section 123", "Article IV", "Clause 1.2", or symbol "§ 45"
        self.pattern = re.compile(
            r"(?=(?:^|\n)(?:Section\s+\d+|Article\s+[I|V|X|L|C]+|Clause\s+\d+\.\d+|§\s*\d+))",
            re.IGNORECASE,
        )

    def split_text(self, text: str) -> List[Dict[str, Any]]:
        """
        Splits legal text, extracting section titles and headers.
        Returns dictionaries containing:
           - text: text content of the chunk
           - metadata: dictionary containing extracted 'section_title'
        """
        splits = self.pattern.split(text)
        chunks = []

        for split in splits:
            split_clean = split.strip()
            if not split_clean:
                continue

            # Extract the section header/title line (first line of the split)
            first_line = split_clean.splitlines()[0].strip()
            section_title = (
                first_line if len(first_line) < 150 else first_line[:147] + "..."
            )

            chunks.append(
                {"text": split_clean, "metadata": {"section_title": section_title}}
            )

        return chunks
