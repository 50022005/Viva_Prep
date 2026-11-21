import logging
import re
from dataclasses import dataclass
from pathlib import Path
from typing import List

import fitz  # PyMuPDF

from app.ingest.chunker import chunk_text

logger = logging.getLogger("vivaprep.ingest.report")


@dataclass
class ParsedReportChunk:
    section: str
    page: int
    text: str


def parse_pdf_report(pdf_path: Path) -> List[ParsedReportChunk]:
    """
    Parses a PDF project report into section-aware chunks with page references.
    Gracefully handles empty PDFs or PDFs with no text layer.
    """
    if not pdf_path.exists():
        logger.warning(f"PDF report not found: {pdf_path}")
        return []

    try:
        doc = fitz.open(str(pdf_path))
    except Exception as e:
        logger.error(f"Failed to open PDF report {pdf_path}: {e}")
        return []

    chunks: List[ParsedReportChunk] = []
    current_section = "Introduction"

    # Regex for typical academic report headings (e.g., "1. Introduction", "Chapter 2: Architecture")
    heading_regex = re.compile(r"^(?:(?:\d+\.?)+\s+|Chapter\s+\d+:?\s+|Section\s+\d+:?\s+)?([A-Z][A-Za-z0-9\s]{2,40})$")

    total_text_chars = 0

    for page_idx in range(len(doc)):
        page_num = page_idx + 1
        page = doc[page_idx]
        text = page.get_text() or ""
        total_text_chars += len(text.strip())

        if not text.strip():
            continue

        # Look for potential headings in the page lines
        lines = text.splitlines()
        page_body_lines: List[str] = []

        for line in lines:
            line_str = line.strip()
            if not line_str:
                continue
            if len(line_str) < 50 and heading_regex.match(line_str):
                # Update current section
                current_section = line_str
            else:
                page_body_lines.append(line_str)

        page_body = "\n".join(page_body_lines)
        if not page_body.strip():
            continue

        page_chunks = chunk_text(page_body)
        for chunk in page_chunks:
            chunks.append(
                ParsedReportChunk(
                    section=current_section,
                    page=page_num,
                    text=chunk
                )
            )

    num_pages = len(doc)
    doc.close()

    if total_text_chars == 0:
        logger.warning(f"PDF {pdf_path.name} contains no extractable text layer.")
        return []

    logger.info(f"Extracted {len(chunks)} chunks from PDF report across {num_pages} pages.")
    return chunks
