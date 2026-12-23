"""Conservative normalization of the trilingual print conversion and Hesychius."""

import re
import unicodedata as ud

from core import greek, nfc, strip

# Some Greek vowels and nu were encoded using Latin type in the PDF.
PDF = str.maketrans("aeiouyµv", "αειουυμν")
GREEK = re.compile("[α-ωΑ-ΩµΆ-ώἀ-῾]")
MARKS = set("\u0300\u0301\u0313\u0314\u0342\u0345\u0308")


def accents(s):
    return {
        (i, m)
        for i, c in enumerate(nfc(s))
        for m in ud.normalize("NFD", c)
        if m in MARKS
    }


def match_lemma(text, lemmas):
    text = text.strip(" ’' .·").lower()
    if not GREEK.search(text) or text.startswith("-"):
        return None
    breathing = {"´": "\u0313", "`": "\u0314"}.get(text[:1])
    raw = text.lstrip("´`").replace(" ", "")
    normalized = nfc(ud.normalize("NFD", raw).translate(PDF))
    key = greek(normalized)
    if len(key) < 3:
        return None
    choices = lemmas.get(key, ())
    if len(choices) == 1:
        return choices[0]
    # Never select a homograph by popularity. Use explicit accents and breathings
    # when present; otherwise leave an ambiguous source word unaligned.
    marks = accents(normalized)
    matching = []
    for candidate in choices:
        cm = accents(candidate)
        if breathing and not any(m == breathing for _, m in cm):
            continue
        if marks <= cm:
            matching.append(candidate)
    return matching[0] if len(matching) == 1 else None


# Keep parenthetical references (including author abbreviations and numbers).
# Sigla outside references often separate two independent Greek glosses.
REFERENCE = re.compile(r"\([^()]*\)")
SIGLA = re.compile(
    r"(?<![A-Za-z])(?:[ASvgnPrpbscqlhNwTfdm]+|[a-zA-Z]|Mosq|margo|marg|Pal|Marc|Coisl)(?![A-Za-z])"
)
GAP = re.compile(r"†|…|\.{2,}|\uFFFD")
GREEK_WORD = re.compile("[α-ω]{2,}")


def clean_gloss(text):
    text = nfc(text).strip()
    refs = []

    def protect(m):
        ref = m[0][1:-1].strip()
        if not ref or SIGLA.fullmatch(ref) or (len(ref) == 1 and ref.isascii()):
            return " "
        ref = re.sub(r"\s*\.{2,}$", "", ref)
        if GAP.search(ref) or not any(c.isalpha() or c.isdigit() for c in ref):
            return " "
        refs.append("(" + ref + ")")
        return f"\ue000{len(refs) - 1}\ue001"

    text = REFERENCE.sub(protect, text)
    # A crux or gap makes its clause unsafe. Keep independent intact sentences.
    if GAP.search(text):
        text = ". ".join(
            s
            for s in re.split(r"(?<!\.)\.(?!\.)\s+|[;·]\s+", text)
            if not GAP.search(s)
        )
        # Avoid stitching disconnected fragments together.
        if not text:
            return ""
    if "(" in text or ")" in text:
        return ""
    text = re.sub(r"\bin marg(?:o|\.)?\b", " ", text)
    text = SIGLA.sub(" · ", text)
    text = text.translate(str.maketrans("", "", "*<>[]{}"))
    text = re.sub(r"\s+", " ", text)
    text = re.sub(r"(?:\s*·\s*)+", " · ", text)
    text = re.sub(r"\s*·\s*([.,:])", r"\1", text)
    text = re.sub(r"([.,:])\s*·\s*", r"\1 ", text)
    text = re.sub(r"\s+([.,:])", r"\1", text).strip(" ·,.:;")
    # Consecutive sigla can each leave a stop behind.
    text = re.sub(r"([.,:·])[.,:·]+", r"\1", text)
    if not GREEK_WORD.search(strip(text)):
        return ""
    return re.sub(r"\ue000(\d+)\ue001", lambda m: refs[int(m[1])], text)
