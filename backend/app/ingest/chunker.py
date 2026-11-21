import re
from typing import List


def chunk_text(
    text: str,
    target_chars: int = 1400,
    min_chars: int = 200,
    overlap_chars: int = 150
) -> List[str]:
    """
    Chunks text by paragraph or sentence boundaries into approximately 300-500 tokens (~1200-1600 chars).
    """
    clean_text = text.strip()
    if not clean_text:
        return []

    if len(clean_text) <= target_chars:
        return [clean_text]

    # Split into paragraphs
    paragraphs = re.split(r"\n\s*\n", clean_text)
    chunks: List[str] = []
    current_chunk: List[str] = []
    current_len = 0

    for para in paragraphs:
        para_clean = para.strip()
        if not para_clean:
            continue

        if current_len + len(para_clean) > target_chars and current_chunk:
            chunk_str = "\n\n".join(current_chunk)
            chunks.append(chunk_str)
            # Overlap with previous paragraph if reasonable
            if len(current_chunk[-1]) <= overlap_chars:
                current_chunk = [current_chunk[-1], para_clean]
                current_len = len(current_chunk[0]) + len(para_clean)
            else:
                current_chunk = [para_clean]
                current_len = len(para_clean)
        else:
            current_chunk.append(para_clean)
            current_len += len(para_clean)

    if current_chunk:
        chunk_str = "\n\n".join(current_chunk)
        if chunks and len(chunk_str) < min_chars:
            chunks[-1] += "\n\n" + chunk_str
        else:
            chunks.append(chunk_str)

    return chunks
