from __future__ import annotations

import re
from dataclasses import dataclass


@dataclass
class ExtractedSection:
    title: str
    text: str
    page: int | None = None


@dataclass
class TextChunk:
    ordinal: int
    section_title: str
    page_number: int | None
    content: str


def split_section(section: ExtractedSection, max_chars: int = 1150, overlap_chars: int = 180) -> list[TextChunk]:
    text = re.sub(r"\s+", " ", section.text).strip()
    if not text:
        return []
    # Preserve paragraph and sentence boundaries before falling back to word boundaries.
    pieces = re.split(r"(?<=[.!?])\s+(?=[A-Z0-9])|\s+(?=\d+[.)]\s)", text)
    chunks: list[str] = []
    current = ""
    for piece in pieces:
        piece = piece.strip()
        if not piece:
            continue
        if current and len(current) + len(piece) + 1 > max_chars:
            chunks.append(current)
            tail = current[-overlap_chars:]
            boundary = tail.find(" ")
            current = (tail[boundary+1:] if boundary >= 0 else tail) + " " + piece
        else:
            current = (current + " " + piece).strip()
    if current:
        chunks.append(current)
    return [TextChunk(i, section.title, section.page, value) for i, value in enumerate(chunks)]


def section_chunks(sections: list[ExtractedSection]) -> list[TextChunk]:
    out = []
    for section in sections:
        for chunk in split_section(section):
            chunk.ordinal = len(out)
            out.append(chunk)
    return out
