import re
from typing import List


def split_by_paragraphs(text: str) -> List[str]:
    """
    Split text by paragraph boundaries.
    Handles multiple blank lines and trims whitespace.
    """
    parts = re.split(r"\n\s*\n", text)
    return [part.strip() for part in parts if part.strip()]


def split_large_paragraph(paragraph: str, max_chars: int) -> List[str]:
    """
    If a paragraph is too large, split it by sentence boundaries.
    If sentences are still too large, fallback to hard character split.
    """
    if len(paragraph) <= max_chars:
        return [paragraph]

    # Split into sentences
    sentences = re.split(r'(?<=[.!?])\s+', paragraph)
    sentences = [s.strip() for s in sentences if s.strip()]

    chunks = []
    current = ""

    for sentence in sentences:
        if len(current) + len(sentence) + 1 <= max_chars:
            current = f"{current} {sentence}".strip()
        else:
            if current:
                chunks.append(current)
            current = sentence

    if current:
        chunks.append(current)

    # Fallback if any chunk is still too large
    final_chunks = []
    for chunk in chunks:
        if len(chunk) <= max_chars:
            final_chunks.append(chunk)
        else:
            start = 0
            while start < len(chunk):
                final_chunks.append(chunk[start:start + max_chars].strip())
                start += max_chars

    return final_chunks


def add_overlap(chunks: List[str], overlap_chars: int) -> List[str]:
    """
    Add character overlap from previous chunk to preserve context.
    """
    if not chunks:
        return []

    overlapped_chunks = [chunks[0]]

    for i in range(1, len(chunks)):
        prev_chunk = chunks[i - 1]
        current_chunk = chunks[i]

        overlap_text = prev_chunk[-overlap_chars:] if len(prev_chunk) > overlap_chars else prev_chunk
        merged = f"{overlap_text} {current_chunk}".strip()
        overlapped_chunks.append(merged)

    return overlapped_chunks


def chunk_text(text: str, max_chars: int = 900, overlap_chars: int = 120) -> List[str]:
    """
    Structure-aware recursive chunking:
    1. Split by paragraphs
    2. Merge small paragraphs
    3. Split oversized paragraphs by sentences
    4. Add overlap
    """
    if not text or not text.strip():
        return []

    paragraphs = split_by_paragraphs(text)

    # Step 1: split oversized paragraphs safely
    processed_parts = []
    for para in paragraphs:
        processed_parts.extend(split_large_paragraph(para, max_chars))

    # Step 2: merge small adjacent parts
    merged_chunks = []
    current = ""

    for part in processed_parts:
        if len(current) + len(part) + 2 <= max_chars:
            current = f"{current}\n\n{part}".strip()
        else:
            if current:
                merged_chunks.append(current)
            current = part

    if current:
        merged_chunks.append(current)

    # Step 3: add overlap
    final_chunks = add_overlap(merged_chunks, overlap_chars)

    return final_chunks