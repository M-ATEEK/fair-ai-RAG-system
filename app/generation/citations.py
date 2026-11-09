import re

MARKER = re.compile(r"\[(\d+(?:\s*,\s*\d+)*)\]")
SENTENCE_END = re.compile(r"(?<=[.!?])\s+")


def parse_citations(text: str, k: int) -> set[int]:
    found = set()
    for group in MARKER.findall(text):
        for num in group.split(","):
            n = int(num.strip())
            if 1 <= n <= k:
                found.add(n)
    return found


def split_sentences(text: str, k: int) -> list[dict]:
    parts = [p.strip() for p in SENTENCE_END.split(text.strip()) if p.strip()]
    return [{"text": p, "citations": sorted(parse_citations(p, k))} for p in parts]
