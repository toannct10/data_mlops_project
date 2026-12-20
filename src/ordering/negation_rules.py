"""Deterministic correction of PhoBERT aspect output for negated revisit intent.

PhoBERT reads "ghé lại" as praise and misses the negation in "không bao giờ ghé lại",
so such a review was shown as POSITIVE. This module never changes the stored
prediction; callers use it as a read-time projection.
"""

import re
import unicodedata

CORRECTION_VERSION = "negation-v1"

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
_FOOD_CRITICISM = re.compile(r"(?<!khong )(?<!chang )(?<!cha )(?<!dau )(?<!ko )\bdo\b(?!\s+(?:dang|an|uong))")


def _fold(text):
    text = unicodedata.normalize("NFD", str(text or "").lower().replace("đ", "d"))
    text = "".join(c for c in text if unicodedata.category(c) != "Mn")
    return re.sub(r"\s+", " ", re.sub(r"[^\w\s]", " ", text)).strip()


def refuses_to_return(text):
    folded = _fold(text)
    return bool(_REVISIT_REFUSAL.search(folded)) and not _DOUBLE_NEGATIVE.search(folded)


def criticises_food(text):
    return bool(_FOOD_CRITICISM.search(_fold(text)))


def correct_aspects(text, aspects):
    """Return ``(aspects, changed)``; the input list is not modified."""
    result = [dict(item) for item in aspects]
    changed = False
    if refuses_to_return(text):
        for item in result:
            if item.get("label") == "RESTAURANT#GENERAL" and str(item.get("sentiment")).lower() != "negative":
                item["sentiment"], item["score"], item["corrected_by"] = "negative", None, CORRECTION_VERSION
                changed = True
        if not any(i.get("label") == "RESTAURANT#GENERAL" for i in result):
            result.append({"label": "RESTAURANT#GENERAL", "sentiment": "negative", "score": None,
                           "corrected_by": CORRECTION_VERSION})
            changed = True
    if criticises_food(text):
        for item in result:
            if item.get("label") == "FOOD#QUALITY" and str(item.get("sentiment")).lower() != "negative":
                item["sentiment"], item["score"], item["corrected_by"] = "negative", None, CORRECTION_VERSION
                changed = True
    return result, changed
