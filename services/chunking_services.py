import re

_SENTENCE_END = re.compile(r"(?<=[.!?])\s+")


def _split_units(text):
    """Split page text into sentences (falling back to the whole text)."""
    units = [u.strip() for u in _SENTENCE_END.split(text.strip()) if u.strip()]
    return units or [text.strip()]


def _word_chunks(words, chunk_size, overlap, page_number):
    chunks = []
    start = 0
    while start < len(words):
        end = start + chunk_size
        chunks.append({"text": " ".join(words[start:end]),
                       "page_number": page_number})
        if end >= len(words):
            break
        start += chunk_size - overlap
    return chunks


def create_chunks(pages, chunk_size=200, overlap=40):
    """Sentence-aware chunking.

    Sentences are packed whole into a chunk up to ``chunk_size`` words;
    the next chunk repeats trailing sentences worth up to ``overlap``
    words. A single sentence longer than ``chunk_size`` falls back to
    plain word windows so nothing is lost.
    """
    if not isinstance(chunk_size, int) or isinstance(chunk_size, bool):
        raise TypeError("chunk_size must be an integer.")
    if not isinstance(overlap, int) or isinstance(overlap, bool):
        raise TypeError("overlap must be an integer.")
    if chunk_size <= 0:
        raise ValueError("chunk_size must be greater than zero.")
    if overlap < 0 or overlap >= chunk_size:
        raise ValueError(
            "overlap must be non-negative and smaller than chunk_size.")

    chunks = []
    for page in pages:
        page_text = page["text"]
        page_number = page["page_number"]
        if not page_text.strip():
            continue

        current = []          # sentences in the chunk being built
        current_words = 0

        def flush():
            if current:
                chunks.append({"text": " ".join(current),
                               "page_number": page_number})

        for unit in _split_units(page_text):
            unit_words = len(unit.split())
            if unit_words > chunk_size:
                flush()
                current, current_words = [], 0
                chunks.extend(_word_chunks(
                    unit.split(), chunk_size, overlap, page_number))
                continue
            if current and current_words + unit_words > chunk_size:
                flush()
                # Seed the next chunk with trailing sentences (overlap).
                seed, seed_words = [], 0
                for sentence in reversed(current):
                    words = len(sentence.split())
                    if seed_words + words > overlap:
                        break
                    seed.insert(0, sentence)
                    seed_words += words
                current, current_words = seed, seed_words
                if current_words + unit_words > chunk_size:
                    current, current_words = [], 0
            current.append(unit)
            current_words += unit_words
        flush()
    return chunks
