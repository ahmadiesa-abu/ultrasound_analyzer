"""Session analysis: duplicate detection, keyframe selection, findings summary."""

import json

from .quality import hamming_distance


def config_from(app_config):
    """Build the analysis config mapping from a Flask config object."""
    return {
        "BLUR_THRESHOLD": app_config["BLUR_THRESHOLD"],
        "EXPOSURE_LOW": app_config["EXPOSURE_LOW"],
        "EXPOSURE_HIGH": app_config["EXPOSURE_HIGH"],
        "CONTRAST_MIN": app_config["CONTRAST_MIN"],
        "DUP_HAMMING_THRESHOLD": app_config["DUP_HAMMING_THRESHOLD"],
        "MAX_KEYFRAMES": app_config["MAX_KEYFRAMES"],
    }


def run_session_analysis(session, cfg):
    """Compute duplicates + keyframes for ``session`` and store findings JSON.

    The caller is responsible for committing the database session afterwards.
    """
    images = list(session.images)

    for img in images:
        img.is_duplicate = False
        img.selected = False

    _mark_duplicates(images, cfg["DUP_HAMMING_THRESHOLD"])

    usable = [
        img
        for img in images
        if not img.is_duplicate and img.quality_label in ("good", "fair")
    ]
    usable.sort(key=_rank_key, reverse=True)
    selected = usable[: cfg["MAX_KEYFRAMES"]]

    if not selected:
        fallback = [img for img in images if not img.is_duplicate]
        fallback.sort(key=_rank_key, reverse=True)
        selected = fallback[: cfg["MAX_KEYFRAMES"]]

    if not selected:
        fallback = list(images)
        fallback.sort(key=_rank_key, reverse=True)
        selected = fallback[: cfg["MAX_KEYFRAMES"]]

    for img in selected:
        img.selected = True

    findings = {
        "summary": {
            "total": len(images),
            "selected": len(selected),
            "duplicates": sum(1 for img in images if img.is_duplicate),
            "poor_quality": sum(1 for img in images if img.quality_label == "poor"),
            "good_quality": sum(1 for img in images if img.quality_label == "good"),
        },
        "keyframe_ids": [img.id for img in selected],
        "images": [
            {
                "id": img.id,
                "name": img.original_name,
                "blur_score": img.blur_score,
                "exposure_mean": img.exposure_mean,
                "exposure_std": img.exposure_std,
                "quality_label": img.quality_label,
                "reasons": img.reasons,
                "is_duplicate": img.is_duplicate,
                "selected": img.selected,
            }
            for img in images
        ],
    }
    session.findings_json = json.dumps(findings, indent=2)
    return findings


def _rank_key(img):
    # Prefer good quality, then sharper, then higher contrast.
    return (
        1 if img.quality_label == "good" else 0,
        img.blur_score or 0.0,
        img.exposure_std or 0.0,
    )


def _mark_duplicates(images, threshold):
    for i in range(len(images)):
        for j in range(i + 1, len(images)):
            a, b = images[i], images[j]
            if a.is_duplicate or b.is_duplicate:
                continue
            if hamming_distance(a.phash, b.phash) <= threshold:
                # Keep the higher-ranked image; flag the other as duplicate.
                loser = b if _rank_key(a) >= _rank_key(b) else a
                loser.is_duplicate = True
