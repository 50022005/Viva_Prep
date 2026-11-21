import math
import re
from dataclasses import dataclass
from typing import List


@dataclass
class Evidence:
    unit_id: str
    file_path: str
    name: str
    qualified_name: str
    kind: str  # function, method, class, module, naive_chunk
    start_line: int
    end_line: int
    source: str
    score: float
    strategy: str
    commit_sha: str = ""

    @property
    def reference_string(self) -> str:
        """Formatted as 'path:start-end @ <short sha>' as required by Section 4."""
        sha_short = self.commit_sha[:7] if self.commit_sha else "head"
        return f"{self.file_path}:{self.start_line}-{self.end_line} @ {sha_short}"


def cosine_similarity(v1: List[float], v2: List[float]) -> float:
    """Compute cosine similarity between two vectors."""
    if not v1 or not v2 or len(v1) != len(v2):
        return 0.0
    dot = sum(a * b for a, b in zip(v1, v2, strict=False))
    norm1 = math.sqrt(sum(a * a for a in v1))
    norm2 = math.sqrt(sum(b * b for b in v2))
    if norm1 == 0.0 or norm2 == 0.0:
        return 0.0
    return float(dot / (norm1 * norm2))


def tokenize_code(text: str) -> List[str]:
    """
    Code-aware tokenizer splitting on punctuation, underscores, and CamelCase boundaries.
    """
    # Split camelCase and PascalCase
    s1 = re.sub(r"([a-z0-9])([A-Z])", r"\1 \2", text)
    # Replace non-alphanumeric with spaces
    tokens = re.findall(r"[A-Za-z0-9_]{2,}", s1)
    sub_tokens = []
    for t in tokens:
        sub_tokens.extend([part.lower() for part in t.split("_") if len(part) >= 2])
    return sub_tokens or [text.lower()]
