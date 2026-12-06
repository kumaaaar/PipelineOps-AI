"""Turn documents into chunks small enough to embed and retrieve.

Runbooks are split by their "## Section" headings, and every chunk starts with
the runbook name, id and category. That way a chunk like "Safety Checks" still
says WHICH runbook it belongs to. Short documents (incidents) stay in one piece.
"""

import re
from typing import Any


def split_document(
    document: dict[str, Any], chunk_size: int = 700, overlap: int = 100
) -> list[dict[str, Any]]:
    if chunk_size <= 0:
        raise ValueError("chunk_size must be positive")
    if overlap < 0 or overlap >= chunk_size:
        raise ValueError("overlap must be >= 0 and smaller than chunk_size")

    text = " ".join(document["text"].split())
    if not text:
        return []

    results = []
    start = 0
    index = 0
    while start < len(text):
        end = min(start + chunk_size, len(text))
        if end < len(text):
            boundary = text.rfind(" ", start + chunk_size // 2, end)
            if boundary > start:
                end = boundary
        chunk_text = text[start:end].strip()
        if chunk_text:
            metadata = dict(document["metadata"])
            metadata["chunk_index"] = index
            results.append({
                "id": f"{document['id']}:chunk:{index:03d}",
                "text": chunk_text,
                "metadata": metadata,
            })
            index += 1
        if end >= len(text):
            break
        start = max(end - overlap, start + 1)
    return results


def split_markdown_sections(document: dict[str, Any], max_chars: int = 900) -> list[dict[str, Any]]:
    """Split a markdown runbook at '## ' headings; prefix each chunk with its context."""
    text = document["text"].strip()
    title_match = re.search(r"^#\s+(.+)$", text, re.MULTILINE)
    title = title_match.group(1).strip() if title_match else document["id"]
    meta = document["metadata"]
    header = f"{title} (runbook {meta.get('runbook_id', '?')}, category {meta.get('failure_category', '?')})"

    # Everything before the first '## ' is the intro (title + id + category); skip the title line.
    parts = re.split(r"^##\s+", text, flags=re.MULTILINE)
    sections = []
    intro = "\n".join(l for l in parts[0].splitlines() if not l.startswith("# ")).strip()
    if intro:
        sections.append(("Overview", intro))
    for part in parts[1:]:
        heading, _, body = part.partition("\n")
        sections.append((heading.strip(), body.strip()))

    chunks = []
    for index, (heading, body) in enumerate(sections):
        if not body:
            continue
        chunk_text = f"{header} - {heading}\n{body}"
        sub_doc = {
            "id": f"{document['id']}:s{index:02d}",
            "text": chunk_text,
            "metadata": {**meta, "section": heading},
        }
        if len(chunk_text) <= max_chars:
            sub_doc["metadata"]["chunk_index"] = 0
            sub_doc["id"] += ":chunk:000"
            chunks.append(sub_doc)
        else:  # a very long section falls back to plain overlapping chunks
            chunks.extend(split_document(sub_doc, chunk_size=max_chars, overlap=100))
    return chunks


def chunk_documents(documents: list[dict[str, Any]]) -> list[dict[str, Any]]:
    chunks = []
    for document in documents:
        if document["metadata"].get("document_type") == "runbook":
            chunks.extend(split_markdown_sections(document))
        else:
            chunks.extend(split_document(document))
    return chunks
