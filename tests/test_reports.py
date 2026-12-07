import io
import json
import os
from urllib import error

from app import config
from app.extensions import db
from app.models import ExamSession
from app.services import reporting
from tests.conftest import make_image


def _create_session(client, language="en"):
    response = client.post(
        "/sessions/new",
        data={
            "patient_ref": "PT-REPORT",
            "operator": "Dr. Test",
            "exam_type": "abdominal",
            "language": language,
        },
    )
    return int(response.headers["Location"].rstrip("/").split("/")[-1])


def _upload(client, session_id):
    return client.post(
        f"/sessions/{session_id}/upload",
        data={"files": [(make_image(1), "a.png"), (make_image(2), "b.png")]},
        content_type="multipart/form-data",
        follow_redirects=True,
    )


def test_upload_drafts_offline_report(client, app):
    session_id = _create_session(client)
    assert _upload(client, session_id).status_code == 200

    with app.app_context():
        session = db.session.get(ExamSession, session_id)
        assert session.report_source == "fallback"
        assert session.report_generated_at is not None
        assert "FINDINGS" not in session.report_text
        assert "abdominal" in session.report_text


def test_generate_edit_and_sign(client, app):
    session_id = _create_session(client)
    _upload(client, session_id)

    generated = client.post(
        f"/sessions/{session_id}/report/generate", follow_redirects=True
    )
    assert generated.status_code == 200

    client.post(
        f"/sessions/{session_id}/report/text",
        data={"report": "CUSTOM REPORT"},
        follow_redirects=True,
    )
    with app.app_context():
        session = db.session.get(ExamSession, session_id)
        assert session.report_text == "CUSTOM REPORT"
        assert session.report_source == "edited"

    client.post(
        f"/sessions/{session_id}/sign",
        data={"signed_by": "Dr. Signer"},
        follow_redirects=True,
    )
    with app.app_context():
        session = db.session.get(ExamSession, session_id)
        assert session.is_signed
        assert session.report_text == "CUSTOM REPORT"

    client.post(
        f"/sessions/{session_id}/report/text",
        data={"report": "LOCKED"},
        follow_redirects=True,
    )
    with app.app_context():
        session = db.session.get(ExamSession, session_id)
        assert session.report_text == "CUSTOM REPORT"


def test_generate_requires_images(client, app):
    session_id = _create_session(client)
    response = client.post(
        f"/sessions/{session_id}/report/generate", follow_redirects=True
    )
    assert response.status_code == 200
    with app.app_context():
        assert db.session.get(ExamSession, session_id).report_text in (None, "")


def test_build_context_and_fallback_narrative():
    class Session:
        exam_type = "abdominal"

    findings = {
        "summary": {
            "total": 4,
            "selected": 2,
            "duplicates": 1,
            "poor_quality": 1,
            "good_quality": 2,
        },
        "images": [
            {
                "name": "a.png",
                "blur_score": 120.0,
                "quality_label": "good",
                "reasons": [],
                "selected": True,
            },
            {
                "name": "b.png",
                "blur_score": 50.0,
                "quality_label": "fair",
                "reasons": ["blurry"],
                "selected": True,
            },
        ],
    }

    context = reporting._build_context(Session(), findings)
    assert context["summary"]["total_images"] == 4
    assert context["quality_concerns"] == {"blurry": 1}
    assert [frame["name"] for frame in context["keyframes"]] == ["a.png", "b.png"]

    narrative = reporting._fallback_narrative(context)
    assert "FINDINGS" not in narrative
    assert "abdominal" in narrative
    assert "IMAGE QUALITY" not in narrative
    assert "IMPRESSION" not in narrative
    assert "RECOMMENDATION" not in narrative
    assert "too dark" not in narrative.lower()


def test_call_llm_parses_response(monkeypatch):
    class FakeResponse:
        def __enter__(self):
            return self

        def __exit__(self, *exc):
            return False

        def read(self):
            return json.dumps(
                {"choices": [{"message": {"content": "AI TEXT"}}]}
            ).encode()

    monkeypatch.setattr(
        reporting.request, "urlopen", lambda req, timeout: FakeResponse()
    )
    cfg = {
        "api_key": "test-key",
        "base_url": "http://example.test/v1",
        "model": "test-model",
        "timeout": 5,
        "enabled": True,
    }
    assert reporting._call_llm({"summary": {}}, cfg) == "AI TEXT"


def test_collects_selected_keyframe_images(client, app):
    session_id = _create_session(client)
    _upload(client, session_id)

    with app.app_context():
        session = db.session.get(ExamSession, session_id)
        findings = json.loads(session.findings_json)
        cfg = {"include_images": True, "max_images": 4, "image_max_px": 256}
        payloads = reporting._collect_keyframe_images(
            session, findings, app.config["STORAGE_DIR"], cfg
        )
        assert payloads
        assert payloads[0].startswith("data:image/jpeg;base64,")


def test_call_llm_includes_vision_content(monkeypatch):
    captured = {}

    class FakeResponse:
        def __enter__(self):
            return self

        def __exit__(self, *exc):
            return False

        def read(self):
            return json.dumps(
                {"choices": [{"message": {"content": "AI TEXT"}}]}
            ).encode()

    def fake_urlopen(req, timeout):
        captured["body"] = json.loads(req.data.decode())
        return FakeResponse()

    monkeypatch.setattr(reporting.request, "urlopen", fake_urlopen)
    cfg = {
        "api_key": "test-key",
        "base_url": "http://example.test/v1",
        "model": "test-model",
        "timeout": 5,
        "enabled": True,
    }
    reporting._call_llm({"summary": {}}, cfg, ["data:image/jpeg;base64,AAA"])
    content = captured["body"]["messages"][1]["content"]
    assert any(part.get("type") == "image_url" for part in content)


def test_call_llm_falls_back_on_error(monkeypatch):
    def boom(req, timeout):
        raise error.URLError("no network")

    monkeypatch.setattr(reporting.request, "urlopen", boom)
    cfg = {
        "api_key": "test-key",
        "base_url": "http://example.test/v1",
        "model": "test-model",
        "timeout": 5,
        "enabled": True,
    }
    assert reporting._call_llm({"summary": {}}, cfg) == ""


def test_call_llm_retries_on_rate_limit(monkeypatch):
    calls = {"n": 0}

    class FakeResponse:
        def __enter__(self):
            return self

        def __exit__(self, *exc):
            return False

        def read(self):
            return json.dumps(
                {"choices": [{"message": {"content": "AI TEXT"}}]}
            ).encode()

    def fake_urlopen(req, timeout):
        calls["n"] += 1
        if calls["n"] == 1:
            raise error.HTTPError(
                req.full_url,
                429,
                "Too Many Requests",
                {"Retry-After": "0"},
                io.BytesIO(b'{"error":{"message":"try again in 1s"}}'),
            )
        return FakeResponse()

    sleeps = []
    monkeypatch.setattr(reporting.request, "urlopen", fake_urlopen)
    monkeypatch.setattr(reporting.time, "sleep", sleeps.append)
    cfg = {
        "api_key": "test-key",
        "base_url": "http://example.test/v1",
        "model": "test-model",
        "timeout": 5,
        "enabled": True,
    }
    assert reporting._call_llm({"summary": {}}, cfg) == "AI TEXT"
    assert calls["n"] == 2
    assert sleeps == [0.0]


def _clear_llm_env(monkeypatch):
    for name in (
        "LLM_API_KEY",
        "GROQ_API_KEY",
        "XAI_API_KEY",
        "GROK_API_KEY",
        "LLM_BASE_URL",
        "LLM_MODEL",
    ):
        monkeypatch.delenv(name, raising=False)


def test_resolve_llm_detects_groq_key(monkeypatch):
    _clear_llm_env(monkeypatch)
    monkeypatch.setenv("XAI_API_KEY", "gsk_test")
    monkeypatch.setenv("LLM_MODEL", "grok-4.7")

    settings = config._resolve_llm()
    assert settings["base_url"] == config.GROQ_BASE_URL
    assert settings["model"] == config.GROQ_MODEL
    assert settings["enabled"] is True


def test_resolve_llm_detects_xai_key(monkeypatch):
    _clear_llm_env(monkeypatch)
    monkeypatch.setenv("XAI_API_KEY", "xai-test")

    settings = config._resolve_llm()
    assert settings["base_url"] == config.XAI_BASE_URL
    assert settings["model"] == config.XAI_MODEL


def test_resolve_llm_disabled_without_key(monkeypatch):
    _clear_llm_env(monkeypatch)
    settings = config._resolve_llm()
    assert settings["enabled"] is False


def test_new_session_stores_language_and_drafts_in_it(client, app):
    session_id = _create_session(client, language="he")
    assert _upload(client, session_id).status_code == 200

    with app.app_context():
        session = db.session.get(ExamSession, session_id)
        assert session.language == "he"
        assert "פרשנות תמונות" in session.report_text
        assert "FINDINGS" not in session.report_text

    page = client.get(f"/sessions/{session_id}/report")
    assert page.status_code == 200
    assert b'lang="he"' in page.data
    assert b'dir="rtl"' in page.data


def test_switch_language_regenerates_report(client, app):
    session_id = _create_session(client)
    _upload(client, session_id)

    with app.app_context():
        assert (
            "Automated image interpretation"
            in db.session.get(ExamSession, session_id).report_text
        )

    client.post(
        f"/sessions/{session_id}/language",
        data={"language": "ar"},
        follow_redirects=True,
    )

    with app.app_context():
        session = db.session.get(ExamSession, session_id)
        assert session.language == "ar"
        assert "لم يتوفر التفسير" in session.report_text
        assert "FINDINGS" not in session.report_text


def test_print_report_contains_only_doctor_report(client, app):
    session_id = _create_session(client)
    _upload(client, session_id)
    client.post(
        f"/sessions/{session_id}/report/text",
        data={"report": "ONLY DOCTOR TEXT"},
        follow_redirects=True,
    )

    page = client.get(f"/sessions/{session_id}/report/print")
    assert page.status_code == 200
    assert b"ONLY DOCTOR TEXT" in page.data
    assert b"Quality summary" not in page.data
    assert b"Keyframes" not in page.data
    assert b"Decision-support prototype" not in page.data


def test_system_prompt_targets_language():
    assert "Hebrew" in reporting._system_prompt("he")
    assert "Arabic" in reporting._system_prompt("ar")
    assert "English" in reporting._system_prompt("en")


def test_delete_session_removes_storage(client, app):
    session_id = _create_session(client)
    _upload(client, session_id)

    upload_dir = os.path.join(app.config["STORAGE_DIR"], "uploads", str(session_id))
    thumb_dir = os.path.join(app.config["STORAGE_DIR"], "thumbs", str(session_id))
    assert os.path.isdir(upload_dir)
    assert os.path.isdir(thumb_dir)

    client.post(f"/sessions/{session_id}/delete", follow_redirects=True)

    assert not os.path.exists(upload_dir)
    assert not os.path.exists(thumb_dir)
    with app.app_context():
        assert db.session.get(ExamSession, session_id) is None


def test_fallback_narrative_arabic():
    context = {
        "summary": {
            "total_images": 2,
            "keyframes_selected": 1,
            "good_quality": 1,
            "poor_quality": 0,
            "duplicates_removed": 0,
        },
        "exam_type": "abdominal",
        "keyframes": [],
        "quality_concerns": {},
    }
    narrative = reporting._fallback_narrative(context, "ar")
    assert "لم يتوفر التفسير" in narrative
    assert "النتائج" not in narrative
    assert "جودة الصورة" not in narrative
    assert "الانطباع" not in narrative
    assert "التوصية" not in narrative


def test_clean_findings_strips_heading_and_markdown():
    assert reporting._clean_findings("Findings:\nThe uterus appears normal.") == (
        "The uterus appears normal."
    )
    assert reporting._clean_findings("Uterus Findings: The uterus appears normal.") == (
        "The uterus appears normal."
    )
    assert reporting._clean_findings("**Findings**\nThe uterus appears normal.") == (
        "The uterus appears normal."
    )
    assert reporting._clean_findings("ממצאים\nהרחם נראה תקין.") == "הרחם נראה תקין."
    assert reporting._clean_findings("النتائج: الرحم يبدو طبيعيًا.") == (
        "الرحم يبدو طبيعيًا."
    )
