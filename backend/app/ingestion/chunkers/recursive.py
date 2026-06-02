from typing import Any, Dict, List

import tiktoken


class RecursiveChunker:
    """Recursively splits text into chunks of target size using token boundaries."""

    def __init__(
        self,
        chunk_size: int = 800,
        chunk_overlap: int = 100,
        model_name: str = "cl100k_base",
    ):
        self.chunk_size = chunk_size
        self.chunk_overlap = chunk_overlap
        self.tokenizer = tiktoken.get_encoding(model_name)

    def count_tokens(self, text: str) -> int:
        return len(self.tokenizer.encode(text))

    def split_text(self, text: str) -> List[str]:
        """Splits the input text based on separators, keeping within token limit."""
        separators = ["\n\n", "\n", ". ", "? ", "! ", " ", ""]
        return self._split(text, separators)

    def _split(self, text: str, separators: List[str]) -> List[str]:
        if self.count_tokens(text) <= self.chunk_size:
            return [text]

        if not separators:
            # Fallback when no separators left: slice by character approximation
            char_limit = self.chunk_size * 4  # Roughly 4 chars per token
            return [text[i : i + char_limit] for i in range(0, len(text), char_limit)]

        separator = separators[0]
        remaining_separators = separators[1:]

        splits = text.split(separator) if separator else list(text)
        chunks = []
        current_chunk = []
        current_tokens = 0

        for split in splits:
            split_with_sep = split + separator if separator else split
            split_tokens = self.count_tokens(split_with_sep)

            if split_tokens > self.chunk_size:
                # If a single split is larger than the limit, recursively split it
                if current_chunk:
                    chunks.append("".join(current_chunk))
                    current_chunk = []
                    current_tokens = 0

                sub_splits = self._split(split, remaining_separators)
                chunks.extend(sub_splits)
                continue

            if current_tokens + split_tokens > self.chunk_size:
                # Chunk threshold reached. Emit chunk and start next one with overlap
                chunks.append("".join(current_chunk))

                # Apply overlap calculation (simple backtrack of segments)
                overlap_chunk = []
                overlap_tokens = 0
                for segment in reversed(current_chunk):
                    seg_tokens = self.count_tokens(segment)
                    if overlap_tokens + seg_tokens <= self.chunk_overlap:
                        overlap_chunk.insert(0, segment)
                        overlap_tokens += seg_tokens
                    else:
                        break
                current_chunk = overlap_chunk
                current_tokens = overlap_tokens

            current_chunk.append(split_with_sep)
            current_tokens += split_tokens

        if current_chunk:
            chunks.append("".join(current_chunk))

        # Clean trailing separators from chunks
        return [c.strip() for c in chunks if c.strip()]
