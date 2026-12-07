"""AI-assisted report drafting from session analysis findings and keyframes.

The selected keyframe images are sent, together with the structured quality
analysis, to any OpenAI-compatible vision chat endpoint so the model can write a
clinical-style report. When no endpoint is configured, or the call fails, a
deterministic narrative describing the technical analysis is produced locally;
that offline narrative never attempts to interpret the images.
"""

import base64
import io
import json
import logging
import os
import re
import time
from urllib import error, request

from PIL import Image

from ..i18n import LANGUAGES, language_prompt_name, translate

_LOGGER = logging.getLogger(__name__)

DEFAULT_BASE_URL = "https://api.groq.com/openai/v1"
DEFAULT_MODEL = "qwen/qwen3.8-27b"

SYSTEM_PROMPT = (
    "You are an ultrasound reporting assistant supporting a qualified clinician. "
    "You are given keyframe images from an ultrasound examination. Write ONLY the "
    "medical findings as plain prose, with no heading, title, labels, or markdown. "
    "Describe only the anatomical structures and observations that are actually "
    "visible in the images and relevant to the stated exam type. Report only what "
    "you can see. Do not comment on image quality, sharpness, brightness, "
    "exposure, darkness, coverage, or any limitation of the images, and do not "
    "explain why something cannot be assessed. Use conservative, hedged language "
    "(for example 'appears', 'consistent with') and never make definitive "
    "malignancy or diagnostic calls. Do not invent measurements, patient history, "
    "or structures you cannot see. If no reliable observation can be made, return "
    "only a short sentence that no diagnostic findings could be identified. "
    "Return plain text only, with no markdown formatting."
)

_FINDINGS_HEADINGS = {
    translate("report.findings", lang=code).strip().lower() for code in LANGUAGES
}


def _system_prompt(lang):
    language = language_prompt_name(lang)
    return (
        f"{SYSTEM_PROMPT} Write the findings in {language}. Return only the "
        f"findings prose, without any heading or section title."
    )


def _is_heading(line):
    core = line.strip().strip("#*_ ").strip().rstrip(":").strip().lower()
    if not core or len(core) > 60:
        return False
    if core in _FINDINGS_HEADINGS:
        return True
    words = core.split()
    return len(words) <= 4 and "finding" in core


def _strip_inline_heading(text):
    low = text.lower()
    for heading in _FINDINGS_HEADINGS:
        for separator in (":", "：", "-", "—"):
            prefix = heading + separator
            if low.startswith(prefix):
                return text[len(prefix) :].lstrip()
    match = re.match(
        r"^\s*(?:#{1,6}\s*)?(?:[A-Za-z ]{0,30})?findings\s*:\s*",
        text,
        re.IGNORECASE,
    )
    return text[match.end() :].lstrip() if match else text


def _clean_findings(text):
    """Remove a leading heading/label the model may add despite instructions."""
    text = (text or "").replace("**", "").strip()
    if not text:
        return text
    lines = text.splitlines()
    while lines and not lines[0].strip():
        lines.pop(0)
    if lines and _is_heading(lines[0]):
        lines = lines[1:]
    return _strip_inline_heading("\n".join(lines).strip()).strip()


def config_from(app_config):
    return {
        "enabled": bool(app_config.get("LLM_ENABLED")),
        "api_key": app_config.get("LLM_API_KEY", ""),
        "base_url": (app_config.get("LLM_BASE_URL") or DEFAULT_BASE_URL).rstrip("/"),
        "model": app_config.get("LLM_MODEL") or DEFAULT_MODEL,
        "timeout": float(app_config.get("LLM_TIMEOUT") or 30),
        "include_images": bool(app_config.get("LLM_INCLUDE_IMAGES", True)),
        "max_images": int(app_config.get("LLM_MAX_IMAGES") or 3),
        "image_max_px": int(app_config.get("LLM_IMAGE_MAX_PX") or 1024),
    }


def generate_report(session, findings, cfg, storage_dir=None):
    """Return ``(narrative, source)`` where source is ``"ai"`` or ``"fallback"``."""
    lang = getattr(session, "language", None) or "en"
    context = _build_context(session, findings, lang)
    if cfg["enabled"]:
        images = _collect_keyframe_images(session, findings, storage_dir, cfg)
        text = _call_llm(context, cfg, images, lang)
        if text:
            return _clean_findings(text), "ai"
    return _fallback_narrative(context, lang), "fallback"


def _build_context(session, findings, lang="en"):
    findings = findings or {}
    summary = findings.get("summary", {}) or {}
    images = findings.get("images", []) or []
    keyframes = [img for img in images if img.get("selected")]
    keyframes.sort(key=lambda img: img.get("blur_score") or 0.0, reverse=True)

    concerns = {}
    for img in images:
        for reason in img.get("reasons") or []:
            concerns[reason] = concerns.get(reason, 0) + 1

    return {
        "exam_type": session.exam_type or translate("fallback.exam_type", lang=lang),
        "lang": lang,
        "summary": {
            "total_images": summary.get("total", len(images)),
            "keyframes_selected": summary.get("selected", len(keyframes)),
            "good_quality": summary.get("good_quality", 0),
            "poor_quality": summary.get("poor_quality", 0),
            "duplicates_removed": summary.get("duplicates", 0),
        },
        "keyframes": [
            {
                "name": img.get("name", ""),
                "sharpness": round(img.get("blur_score") or 0.0, 1),
                "quality": img.get("quality_label", "unknown"),
                "concerns": img.get("reasons") or [],
            }
            for img in keyframes
        ],
        "quality_concerns": concerns,
    }


def _collect_keyframe_images(session, findings, storage_dir, cfg):
    """Return selected keyframes as JPEG data URLs, largest/sharpest first."""
    if not cfg.get("include_images") or not storage_dir:
        return []
    selected_ids = {
        img.get("id")
        for img in (findings or {}).get("images", [])
        if img.get("selected")
    }
    images = [img for img in session.images if img.id in selected_ids]
    images.sort(key=lambda img: img.blur_score or 0.0, reverse=True)
    images = images[: cfg.get("max_images", 4)]

    upload_dir = os.path.join(storage_dir, "uploads", str(session.id))
    payloads = []
    for img in images:
        try:
            payloads.append(
                _encode_image(
                    os.path.join(upload_dir, img.stored_name),
                    cfg.get("image_max_px", 1024),
                )
            )
        except (OSError, ValueError):
            continue
    return payloads


def _encode_image(path, max_px):
    with Image.open(path) as image:
        image.load()
        rgb = image.convert("RGB")
        rgb.thumbnail((max_px, max_px))
        buffer = io.BytesIO()
        rgb.save(buffer, "JPEG", quality=85)
    encoded = base64.b64encode(buffer.getvalue()).decode("ascii")
    return f"data:image/jpeg;base64,{encoded}"


def _ai_context(context):
    """Strip image-quality metrics so the model focuses on clinical findings."""
    summary = context.get("summary", {})
    return {
        "exam_type": context.get("exam_type"),
        "summary": {
            "total_images": summary.get("total_images"),
            "keyframes_selected": summary.get("keyframes_selected"),
        },
        "keyframes": [frame.get("name") for frame in context.get("keyframes", [])],
    }


def _user_prompt(context, has_images, lang="en"):
    language = language_prompt_name(lang)
    if has_images:
        intro = (
            "Draft only the medical findings from the attached keyframe images. "
            "Report the anatomical observations visible for the stated exam type. "
            "Do not describe image quality, sharpness, brightness, or limitations, "
            f"and do not add a heading. Write in {language}.\n\n"
        )
    else:
        intro = (
            "No keyframe images are available. Do not report clinical findings; "
            "return only a short sentence stating that no diagnostic findings "
            f"could be identified. Write in {language}.\n\n"
        )
    return f"{intro}Analysis data (JSON):\n{json.dumps(_ai_context(context), indent=2)}"


def _call_llm(context, cfg, images=None, lang="en"):
    images = images or []
    prompt = _user_prompt(context, bool(images), lang)
    if images:
        content = [{"type": "text", "text": prompt}]
        content.extend(
            {"type": "image_url", "image_url": {"url": url}} for url in images
        )
        user_message = {"role": "user", "content": content}
    else:
        user_message = {"role": "user", "content": prompt}

    token_param = (
        "max_completion_tokens"
        if "api.groq.com" in cfg.get("base_url", "")
        else "max_tokens"
    )
    payload = {
        "model": cfg["model"],
        "messages": [
            {"role": "system", "content": _system_prompt(lang)},
            user_message,
        ],
        "temperature": 0.2,
        token_param: 900,
    }
    req = request.Request(
        f"{cfg['base_url']}/chat/completions",
        data=json.dumps(payload).encode("utf-8"),
        headers={
            "Content-Type": "application/json",
            "Accept": "application/json",
            # Some providers sit behind Cloudflare, which rejects the default
            # Python-urllib signature (error 1010) unless a UA is supplied.
            "User-Agent": "ultrasound-analyzer/1.0",
        },
        method="POST",
    )
    if cfg["api_key"]:
        req.add_header("Authorization", f"Bearer {cfg['api_key']}")

    max_attempts = 3
    for attempt in range(1, max_attempts + 1):
        try:
            with request.urlopen(req, timeout=cfg["timeout"]) as response:
                body = json.loads(response.read().decode("utf-8"))
            return (body["choices"][0]["message"]["content"] or "").strip()
        except error.HTTPError as exc:
            detail = ""
            try:
                detail = exc.read().decode("utf-8", "replace")[:500]
            except OSError:
                pass
            retryable = exc.code == 429 or 500 <= exc.code < 600
            if retryable and attempt < max_attempts:
                delay = _retry_delay(exc, detail, attempt)
                _LOGGER.warning(
                    "LLM endpoint HTTP %s; retrying in %.1fs (attempt %d/%d): %s",
                    exc.code,
                    delay,
                    attempt,
                    max_attempts,
                    detail,
                )
                time.sleep(delay)
                continue
            _LOGGER.warning("LLM endpoint returned HTTP %s: %s", exc.code, detail)
            return ""
        except (error.URLError, KeyError, IndexError, ValueError, TimeoutError) as exc:
            _LOGGER.warning("LLM request failed: %s", exc)
            return ""
    return ""


def _retry_delay(exc, detail, attempt):
    """Seconds to wait before retrying, honouring Retry-After when present."""
    retry_after = exc.headers.get("Retry-After") if exc.headers else None
    if retry_after:
        try:
            return min(max(float(retry_after), 0.0), 15.0)
        except (TypeError, ValueError):
            pass
    match = re.search(r"try again in ([\d.]+)s", detail or "")
    if match:
        return min(float(match.group(1)) + 0.5, 15.0)
    return min(2.0 * attempt, 8.0)


def _fallback_narrative(context, lang="en"):
    def tr(key, **kwargs):
        return translate(key, lang=lang, **kwargs)

    summary = context["summary"]
    total = summary["total_images"]
    selected = summary["keyframes_selected"]
    exam_type = context["exam_type"]

    lines = [
        tr("fallback.no_ai"),
        "",
        tr(
            "fallback.summary",
            total=total,
            exam_type=exam_type,
            selected=selected,
        ),
    ]

    return "\n".join(lines)
