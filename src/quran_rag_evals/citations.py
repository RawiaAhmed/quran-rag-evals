"""Find verse references in model output. No model needed."""

from __future__ import annotations

import re

# 2:153, 94:5-6. Lookarounds stop "12:30:45" or "1112:3" from matching in part.
_REF = re.compile(r"(?<![\d:])(\d{1,3}):(\d{1,3})(?:\s*[-–]\s*(\d{1,3}))?(?![\d:])")
_BRACKETED = re.compile(r"[\[(][^\[\]()]*\d{1,3}:\d{1,3}[^\[\]()]*[\])]")
_ARABIC_DIGITS = str.maketrans("٠١٢٣٤٥٦٧٨٩", "0123456789")
MAX_RANGE = 10  # a wider "range" is a typo or a whole passage, not a citation


# Verses per surah in the standard Hafs numbering: 6,236 in total.
SURAH_LENGTHS = [7, 286, 200, 176, 120, 165, 206, 75, 129, 109, 123, 111, 43, 52, 99, 128, 111, 110, 98, 135,
                 112, 78, 118, 64, 77, 227, 93, 88, 69, 60, 34, 30, 73, 54, 45, 83, 182, 88, 75, 85, 54, 53, 89,
                 59, 37, 35, 38, 29, 18, 45, 60, 49, 62, 55, 78, 96, 29, 22, 24, 13, 14, 11, 11, 18, 12, 12, 30,
                 52, 52, 44, 28, 28, 20, 56, 40, 31, 50, 40, 46, 42, 29, 19, 36, 25, 22, 17, 19, 26, 30, 20, 15,
                 21, 11, 8, 8, 19, 5, 8, 8, 11, 11, 8, 3, 9, 5, 4, 7, 3, 6, 3, 5, 4, 5, 6]
KNOWN_VERSES = {f"{s}:{a}" for s, n in enumerate(SURAH_LENGTHS, start=1) for a in range(1, n + 1)}


def find_refs(text: str) -> list[str]:
    """Every cited verse, in order, without duplicates. Ranges are expanded."""
    refs: list[str] = []
    for surah, start, end in _REF.findall(text.translate(_ARABIC_DIGITS)):
        first, last = int(start), int(end) if end else int(start)
        if not 0 <= last - first <= MAX_RANGE:
            last = first
        refs += [f"{int(surah)}:{a}" for a in range(first, last + 1)]
    return list(dict.fromkeys(refs))


def strip_refs(text: str) -> str:
    text = _REF.sub("", _BRACKETED.sub("", text.translate(_ARABIC_DIGITS)))
    return re.sub(r"\s+([.,!?؟،])", r"\1", re.sub(r"\s+", " ", text)).strip()


def parse_claim(text: str, verses: list[str]) -> dict:
    """References count wherever the model put them: in the list or in the sentence."""
    return {"text": strip_refs(text), "refs": find_refs(" , ".join([*verses, text]))}
