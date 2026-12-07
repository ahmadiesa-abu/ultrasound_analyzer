import json
import os
import shutil
import tempfile
from datetime import UTC, datetime

from flask import (
    Blueprint,
    abort,
    current_app,
    flash,
    g,
    redirect,
    render_template,
    request,
    send_from_directory,
    url_for,
)

from .. import i18n
from ..extensions import db
from ..models import AuditEvent, ExamSession, Image
from ..services import analysis, ingest, reporting

bp = Blueprint("sessions", __name__)


def _set_lang(session):
    """Bind the request language to the session's saved language."""
    g.lang = i18n.normalize_language(session.language if session else None)


def _t(key, **kwargs):
    return i18n.translate(key, lang=getattr(g, "lang", None), **kwargs)


def _purge_session_storage(session_id):
    """Remove a session's uploaded images and thumbnails from disk."""
    storage_dir = current_app.config["STORAGE_DIR"]
    for folder in ("uploads", "thumbs"):
        shutil.rmtree(
            os.path.join(storage_dir, folder, str(session_id)), ignore_errors=True
        )


def _analysis_cfg():
    return analysis.config_from(current_app.config)


def _load_findings(session):
    try:
        return json.loads(session.findings_json or "{}")
    except json.JSONDecodeError:
        return {}


def _draft_report(session, findings):
    """Generate a narrative draft and stage it on the session (no commit)."""
    text, source = reporting.generate_report(
        session,
        findings,
        reporting.config_from(current_app.config),
        storage_dir=current_app.config["STORAGE_DIR"],
    )
    session.report_text = text
    session.report_source = source
    session.report_generated_at = datetime.now(UTC)
    return text, source


@bp.route("/")
def index():
    sessions = ExamSession.query.order_by(ExamSession.created_at.desc()).all()
    return render_template("index.html", sessions=sessions)


@bp.route("/sessions/new", methods=["GET", "POST"])
def new_session():
    if request.method == "POST":
        language = i18n.normalize_language(request.form.get("language"))
        session = ExamSession(
            patient_ref=request.form.get("patient_ref", "").strip(),
            operator=request.form.get("operator", "").strip(),
            exam_type=request.form.get("exam_type", "").strip(),
            language=language,
        )
        db.session.add(session)
        db.session.commit()
        _set_lang(session)
        flash(_t("flash.session_created"))
        return redirect(url_for("sessions.detail", session_id=session.id))
    return render_template("new_session.html")


@bp.route("/sessions/<int:session_id>")
def detail(session_id):
    session = db.get_or_404(ExamSession, session_id)
    _set_lang(session)
    findings = _load_findings(session)
    return render_template(
        "session_detail.html",
        session=session,
        findings=findings,
        frame_interval=current_app.config["FRAME_INTERVAL_SECONDS"],
        max_video_frames=current_app.config["MAX_VIDEO_FRAMES"],
    )


@bp.route("/sessions/<int:session_id>/upload", methods=["POST"])
def upload(session_id):
    session = db.get_or_404(ExamSession, session_id)
    _set_lang(session)
    if session.is_signed:
        flash(_t("flash.upload_locked"))
        return redirect(url_for("sessions.detail", session_id=session.id))

    cfg = _analysis_cfg()
    image_exts = current_app.config["ALLOWED_EXTENSIONS"]
    video_exts = current_app.config["VIDEO_EXTENSIONS"]
    storage_dir = current_app.config["STORAGE_DIR"]
    max_frames = current_app.config["MAX_VIDEO_FRAMES"]
    interval = _parse_interval(request.form.get("interval"))

    saved = 0
    errors = []
    with tempfile.TemporaryDirectory() as workdir:
        for name, stream in ingest.iter_inputs(
            request.files.getlist("files"),
            image_exts,
            video_exts,
            workdir,
            interval,
            max_frames,
        ):
            try:
                fields = ingest.save_image(name, stream, session.id, storage_dir, cfg)
            except ValueError as exc:
                errors.append(str(exc))
                continue
            db.session.add(Image(session_id=session.id, **fields))
            saved += 1

    db.session.commit()

    if saved:
        findings = analysis.run_session_analysis(session, cfg)
        _, source = _draft_report(session, findings)
        db.session.add(
            AuditEvent(
                action="upload_images",
                actor=session.operator or "unknown",
                entity="ExamSession",
                entity_id=str(session.id),
                detail=(
                    f"{saved} image(s) ingested (frame gap {interval:g}s); "
                    f"report drafted ({source})"
                ),
            )
        )
        db.session.commit()
        flash(_t("flash.uploaded", saved=saved))
    else:
        flash(_t("flash.no_valid_upload"))

    for message in errors:
        flash(message)

    return redirect(url_for("sessions.detail", session_id=session.id))


def _parse_interval(raw):
    default = current_app.config["FRAME_INTERVAL_SECONDS"]
    if not raw:
        return default
    try:
        value = float(raw)
    except (TypeError, ValueError):
        return default
    return min(max(value, 0.1), 600.0)


@bp.route("/sessions/<int:session_id>/delete", methods=["POST"])
def delete_session(session_id):
    session = db.get_or_404(ExamSession, session_id)
    _set_lang(session)
    db.session.delete(session)
    db.session.commit()
    _purge_session_storage(session_id)
    flash(_t("flash.session_deleted"))
    return redirect(url_for("sessions.index"))


@bp.route("/sessions/<int:session_id>/report")
def report(session_id):
    session = db.get_or_404(ExamSession, session_id)
    _set_lang(session)
    return render_template("report.html", session=session)


@bp.route("/sessions/<int:session_id>/report/print")
def print_report(session_id):
    session = db.get_or_404(ExamSession, session_id)
    _set_lang(session)
    return render_template("print_report.html", session=session)


@bp.route("/sessions/<int:session_id>/language", methods=["POST"])
def set_language(session_id):
    session = db.get_or_404(ExamSession, session_id)
    _set_lang(session)
    if session.is_signed:
        flash(_t("flash.edit_locked"))
        return redirect(url_for("sessions.report", session_id=session.id))

    language = i18n.normalize_language(request.form.get("language"))
    if language != session.language:
        session.language = language
        g.lang = language
        if session.report_source in ("ai", "fallback") and session.report_text:
            _draft_report(session, _load_findings(session))
    db.session.commit()
    flash(_t("flash.language_updated"))
    return redirect(url_for("sessions.report", session_id=session.id))


@bp.route("/sessions/<int:session_id>/report/generate", methods=["POST"])
def generate_report(session_id):
    session = db.get_or_404(ExamSession, session_id)
    _set_lang(session)
    if session.is_signed:
        flash(_t("flash.generate_locked"))
        return redirect(url_for("sessions.report", session_id=session.id))

    findings = _load_findings(session)
    if not findings.get("images"):
        flash(_t("flash.upload_before_generate"))
        return redirect(url_for("sessions.report", session_id=session.id))

    _, source = _draft_report(session, findings)
    db.session.add(
        AuditEvent(
            action="generate_report",
            actor=session.operator or "system",
            entity="ExamSession",
            entity_id=str(session.id),
            detail=f"Report drafted by AI ({source})",
        )
    )
    db.session.commit()
    if source == "ai":
        flash(_t("flash.ai_generated"))
    else:
        flash(_t("flash.offline_drafted"))
    return redirect(url_for("sessions.report", session_id=session.id))


@bp.route("/sessions/<int:session_id>/report/text", methods=["POST"])
def save_report(session_id):
    session = db.get_or_404(ExamSession, session_id)
    _set_lang(session)
    if session.is_signed:
        flash(_t("flash.edit_locked"))
        return redirect(url_for("sessions.report", session_id=session.id))
    session.report_text = request.form.get("report", "")
    session.report_source = "edited"
    db.session.add(
        AuditEvent(
            action="edit_report",
            actor=session.operator or "system",
            entity="ExamSession",
            entity_id=str(session.id),
            detail="Report narrative edited by clinician",
        )
    )
    db.session.commit()
    flash(_t("flash.report_saved"))
    return redirect(url_for("sessions.report", session_id=session.id))


@bp.route("/sessions/<int:session_id>/sign", methods=["POST"])
def sign(session_id):
    session = db.get_or_404(ExamSession, session_id)
    _set_lang(session)
    if session.is_signed:
        flash(_t("flash.report_already_signed"))
        return redirect(url_for("sessions.report", session_id=session.id))

    if not (session.report_text or "").strip():
        findings = _load_findings(session)
        if findings.get("images"):
            _draft_report(session, findings)

    signer = request.form.get("signed_by", "").strip() or session.operator or "Unknown"
    session.notes = session.report_text or session.notes or ""
    session.signed_by = signer
    session.signed_at = datetime.now(UTC)
    db.session.add(
        AuditEvent(
            action="sign_report",
            actor=signer,
            entity="ExamSession",
            entity_id=str(session.id),
            detail="Report signed by clinician",
        )
    )
    db.session.commit()
    flash(_t("flash.report_signed"))
    return redirect(url_for("sessions.report", session_id=session.id))


@bp.route("/media/<int:session_id>/<path:filename>")
def media(session_id, filename):
    if not db.session.get(ExamSession, session_id):
        abort(404)
    directory = os.path.join(
        current_app.config["STORAGE_DIR"], "uploads", str(session_id)
    )
    return send_from_directory(directory, filename)


@bp.route("/thumb/<int:session_id>/<path:filename>")
def thumb(session_id, filename):
    if not db.session.get(ExamSession, session_id):
        abort(404)
    directory = os.path.join(
        current_app.config["STORAGE_DIR"], "thumbs", str(session_id)
    )
    return send_from_directory(directory, filename)
