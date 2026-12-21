"""Deterministic correction of PhoBERT aspect output for explicit complaints.

PhoBERT reads "ghé lại" as praise, misses the negation in "không bao giờ ghé lại", and
does not treat "dở" (bad) in a short drink review as a complaint, so such reviews were shown
as POSITIVE or NEUTRAL. This module never changes the stored prediction; callers use it
as a read-time projection.
"""

import re
import unicodedata

CORRECTION_VERSION = "negation-v3"
# A positive aspect below this score cannot outweigh an explicit complaint in the same text.
WEAK_POSITIVE = 0.6

_VERBS = r"(?:quay lai|quay tro lai|ghe lai|ghe|den lai|den(?!\s+noi)|mua lai|mua|order lai|an lai|uong lai|ung ho|tro lai)"
# "khong bao gio ghe lai", "se khong quay lai", "khong den nua", "het ghe", "khong co lan sau".
_REVISIT_REFUSAL = re.compile(
    rf"(?:\b(?:khong|chang|cha|dung)\b"
    rf"(?:\s+(?:bao gio|con|se|muon|can|nen|co the|dam|thay can))*\s+{_VERBS}\b)"
    r"|(?:\bkhong\s+co\s+lan\s+(?:sau|hai|thu\s+hai)\b)"
    r"|(?:\bhet\s+(?:quay lai|ghe|den)\b)"
)
# "khong the khong quay lai" is a double negative, i.e. praise.
_DOUBLE_NEGATIVE = re.compile(r"\bkhong\s+(?:the|the nao|nen)\s+khong\b|\bkhong\s+the\s+nao\s+khong\b")
# Matched on accented text: without accents "dở" collides with "do" (because) and "đó".
_BAD_TASTE = re.compile(
    r"(?<![\w])(?<!không )(?<!chẳng )(?<!chả )(?<!đâu )(?<!ko )dở(?![\w])(?!\s+dang)"
)
# Taste complaints written with negation: "khong hop khau vi", "khong vua mieng", "kho uong".
_BAD_TASTE_PHRASE = re.compile(
    r"\bkhong\s+(?:hop|hop\s+voi)\s+(?:khau\s+vi|vi|mieng)\b|\bkhong\s+vua\s+mieng\b"
    r"|\bkhong\s+dung\s+vi\b|\bkho\s+(?:uong|an|nuot)\b|\bkhong\s+ngon\b"
)
_BAD_VALUE = re.compile(
    r"\bkhong\s+xung\s+(?:dang|voi)\b|\buong\s+tien\b|\bphi\s+tien\b|\bdat\s+ma\s+(?:do|te|khong ngon)\b"
)
_DRINK_WORDS = re.compile(r"\b(?:uong|nuoc|tra|cafe|ca phe|sinh to|matcha|tra sua|do uong|thuc uong)\b")
_QUALITY = {"FOOD#QUALITY", "DRINKS#QUALITY"}


def _fold(text):
    text = unicodedata.normalize("NFD", str(text or "").lower().replace("đ", "d"))
    text = "".join(c for c in text if unicodedata.category(c) != "Mn")
    return re.sub(r"\s+", " ", re.sub(r"[^\w\s]", " ", text)).strip()


def _accented(text):
    return re.sub(r"\s+", " ", unicodedata.normalize("NFC", str(text or "").lower())).strip()


def refuses_to_return(text):
    folded = _fold(text)
    return bool(_REVISIT_REFUSAL.search(folded)) and not _DOUBLE_NEGATIVE.search(folded)


def criticises_taste(text):
    if _BAD_TASTE.search(_accented(text)):
        return True
    folded = _fold(text)
    return bool(_BAD_TASTE_PHRASE.search(folded)) and not _DOUBLE_NEGATIVE.search(folded)


def criticises_value(text):
    return bool(_BAD_VALUE.search(_fold(text)))


def _negate(item):
    item["sentiment"], item["score"], item["corrected_by"] = "negative", None, CORRECTION_VERSION


def correct_aspects(text, aspects):
    """Return ``(aspects, changed)``; the input list is not modified."""
    result = [dict(item) for item in aspects]
    original = [dict(item) for item in result]
    refusal, taste, value = refuses_to_return(text), criticises_taste(text), criticises_value(text)
    if not (refusal or taste or value):
        return result, False

    def is_negative(item):
        return str(item.get("sentiment")).lower() == "negative"

    if refusal:
        general = [i for i in result if i.get("label") == "RESTAURANT#GENERAL"]
        for item in general:
            if not is_negative(item):
                _negate(item)
        if not general:
            result.append({"label": "RESTAURANT#GENERAL", "sentiment": "negative", "score": None,
                           "corrected_by": CORRECTION_VERSION})
    if taste:
        quality = [i for i in result if i.get("label") in _QUALITY]
        for item in quality:
            if not is_negative(item):
                _negate(item)
        if not quality:
            label = "DRINKS#QUALITY" if _DRINK_WORDS.search(_fold(text)) else "FOOD#QUALITY"
            result.append({"label": label, "sentiment": "negative", "score": None,
                           "corrected_by": CORRECTION_VERSION})
    if value:
        for item in result:
            if str(item.get("label", "")).endswith("#PRICES") and not is_negative(item):
                _negate(item)
    # A weak positive guess cannot stand next to an explicit complaint in the same review.
    result = [
        i for i in result
        if not (str(i.get("sentiment")).lower() == "positive"
                and (i.get("score") is None or i["score"] < WEAK_POSITIVE))
    ]
    return result, result != original
