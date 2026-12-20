"""Versioned, read-only relevance projection over existing real ABSA predictions.

Never updates historical facts or runs the encoder on a Streamlit rerender.
Cached aggregate labels are recomputed from their original aspect predictions.
"""

import hashlib
from functools import lru_cache
from pathlib import Path

from src.ordering.negation_rules import CORRECTION_VERSION, correct_aspects
from src.ordering.sentiment import overall_sentiment

PROJECTION_VERSION = "gate-first-v3+" + CORRECTION_VERSION


@lru_cache(maxsize=1)
def projection_version():
    paths = (
        "models/phobert_absa/relevance.joblib",
        "models/phobert_absa/relevance_config.json",
        "config/review_relevance_rules.json",
    )
    return PROJECTION_VERSION + ":" + ":".join(
        hashlib.sha256(Path(path).read_bytes()).hexdigest() for path in paths
    )


@lru_cache(maxsize=512)
def cached_gate(text, version):
    from src.foody.review_models.relevance import relevance_gate

    return relevance_gate(text)


def project_analysis(text, analysis):
    if not str(text or "").strip():
        return {"status": "UNAVAILABLE"}
    try:
        version = projection_version()
        gate = cached_gate(text, version)
        if gate["relevance_label"] == "NOT_RELEVANT":
            result = {"overall_sentiment": "NOT_RELEVANT", "aspects": [],
                      "aspect_status": "SKIPPED_NOT_RELEVANT"}
        elif gate["relevance_label"] == "RELEVANT":
            if analysis["status"] != "SUCCESS":
                return analysis
            result = dict(analysis["result"])
            # Fix known model blind spots (negated revisit intent) without touching stored data.
            result["aspects"], _ = correct_aspects(text, result.get("aspects", []))
            # Do not infer sentiment from stars or trust a legacy cached aggregate.
            result["overall_sentiment"] = overall_sentiment(result.get("aspects", []))[0]
        else:
            return {"status": "UNAVAILABLE"}
        result["metadata"] = {
            **analysis.get("result", {}).get("metadata", {}),
            "relevance_gate": gate, "projection_version": version,
        }
        return {"status": "SUCCESS", "result": result}
    except Exception:
        # Missing/incompatible artifacts must not produce an invented label.
        return {"status": "UNAVAILABLE"}
