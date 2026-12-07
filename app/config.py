import logging
import os
from pathlib import Path
from typing import ClassVar

from dotenv import load_dotenv

BASE_DIR = Path(__file__).resolve().parent.parent

# Load .env before the Config attributes below are evaluated so settings apply
# regardless of how the app is launched (flask, wsgi, gunicorn, ...).
load_dotenv(BASE_DIR / ".env")

_LOG = logging.getLogger(__name__)

GROQ_BASE_URL = "https://api.groq.com/openai/v1"
GROQ_MODEL = "qwen/qwen3.8-27b"
XAI_BASE_URL = "https://api.x.ai/v1"
XAI_MODEL = "grok-4.7"


def _resolve_llm():
    """Resolve the AI provider from env, auto-detecting Groq vs xAI by key.

    Groq (groq.com) and Grok (xAI) are different services. Groq keys start with
    ``gsk_`` and are served from ``api.groq.com``; xAI keys start with ``xai-``
    and are served from ``api.x.ai``. The key is honoured even if it was placed
    in the "wrong" env var so a shared ``.env`` keeps working.
    """
    key = (
        os.environ.get("LLM_API_KEY")
        or os.environ.get("GROQ_API_KEY")
        or os.environ.get("XAI_API_KEY")
        or os.environ.get("GROK_API_KEY")
        or ""
    )
    explicit_url = os.environ.get("LLM_BASE_URL", "").rstrip("/")
    explicit_model = os.environ.get("LLM_MODEL", "")

    if explicit_url:
        base_url = explicit_url
    elif key.startswith("gsk_") or os.environ.get("GROQ_API_KEY"):
        base_url = GROQ_BASE_URL
    elif key.startswith("xai-") or os.environ.get("XAI_API_KEY"):
        base_url = XAI_BASE_URL
    else:
        base_url = GROQ_BASE_URL

    is_groq = "api.groq.com" in base_url
    if explicit_model:
        # Model ids are provider-specific; avoid sending `grok-*` to Groq or a
        # namespaced Groq model (e.g. `qwen/...`) to xAI.
        if is_groq and explicit_model.startswith("grok-"):
            _LOG.warning(
                "LLM_MODEL=%s is an xAI model but a Groq endpoint is configured; "
                "using %s instead.",
                explicit_model,
                GROQ_MODEL,
            )
            model = GROQ_MODEL
        elif not is_groq and "/" in explicit_model:
            _LOG.warning(
                "LLM_MODEL=%s is not an xAI model; using %s instead.",
                explicit_model,
                XAI_MODEL,
            )
            model = XAI_MODEL
        else:
            model = explicit_model
    else:
        model = GROQ_MODEL if is_groq else XAI_MODEL

    return {
        "api_key": key,
        "base_url": base_url,
        "model": model,
        "enabled": bool(key or explicit_url),
    }


_LLM = _resolve_llm()


class Config:
    SECRET_KEY = os.environ.get("SECRET_KEY", "dev-insecure-key-change-me")
    SQLALCHEMY_DATABASE_URI = os.environ.get(
        "DATABASE_URL", f"sqlite:///{BASE_DIR / 'app.db'}"
    )
    SQLALCHEMY_TRACK_MODIFICATIONS = False

    STORAGE_DIR = os.environ.get("STORAGE_DIR", str(BASE_DIR / "storage"))

    MAX_CONTENT_LENGTH = 200 * 1024 * 1024
    ALLOWED_EXTENSIONS: ClassVar[set[str]] = {
        "png",
        "jpg",
        "jpeg",
        "tif",
        "tiff",
        "bmp",
        "dcm",
        "dicom",
    }
    VIDEO_EXTENSIONS: ClassVar[set[str]] = {
        "mp4",
        "mov",
        "avi",
        "mkv",
        "webm",
        "m4v",
    }

    MAX_KEYFRAMES = int(os.environ.get("MAX_KEYFRAMES", "8"))
    BLUR_THRESHOLD = float(os.environ.get("BLUR_THRESHOLD", "40"))
    EXPOSURE_LOW = float(os.environ.get("EXPOSURE_LOW", "25"))
    EXPOSURE_HIGH = float(os.environ.get("EXPOSURE_HIGH", "230"))
    CONTRAST_MIN = float(os.environ.get("CONTRAST_MIN", "15"))
    DUP_HAMMING_THRESHOLD = int(os.environ.get("DUP_HAMMING_THRESHOLD", "6"))

    FRAME_INTERVAL_SECONDS = float(os.environ.get("FRAME_INTERVAL_SECONDS", "2"))
    MAX_VIDEO_FRAMES = int(os.environ.get("MAX_VIDEO_FRAMES", "60"))

    # AI report drafting. Groq (open models, `gsk_` key) and xAI Grok (`xai-`
    # key) are both supported and auto-detected; LLM_BASE_URL overrides the
    # provider. Other OpenAI-compatible endpoints (Ollama, vLLM, ...) also work
    # via LLM_BASE_URL. Disabled unless a key/base URL is set; otherwise the
    # deterministic offline narrative is used.
    LLM_API_KEY = _LLM["api_key"]
    LLM_BASE_URL = _LLM["base_url"]
    LLM_MODEL = _LLM["model"]
    LLM_TIMEOUT = float(os.environ.get("LLM_TIMEOUT", "30"))
    LLM_ENABLED = _LLM["enabled"]
    # Vision: send selected keyframes so the model can report findings. Groq's
    # vision model accepts up to 3 images per request, hence the default cap.
    # Disable to send only the structured quality metrics (no images leave the host).
    LLM_INCLUDE_IMAGES = os.environ.get("LLM_INCLUDE_IMAGES", "true").lower() not in {
        "0",
        "false",
        "no",
    }
    LLM_MAX_IMAGES = int(os.environ.get("LLM_MAX_IMAGES", "3"))
    LLM_IMAGE_MAX_PX = int(os.environ.get("LLM_IMAGE_MAX_PX", "1024"))
