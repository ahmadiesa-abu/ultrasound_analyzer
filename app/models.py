from datetime import UTC, datetime

from .extensions import db


def utcnow():
    return datetime.now(UTC)


class ExamSession(db.Model):
    __tablename__ = "exam_session"

    id = db.Column(db.Integer, primary_key=True)
    patient_ref = db.Column(db.String(120), default="")
    operator = db.Column(db.String(120), default="")
    exam_type = db.Column(db.String(120), default="")
    language = db.Column(db.String(5), default="en", nullable=False)
    notes = db.Column(db.Text, default="")
    report_text = db.Column(db.Text, default="")
    report_source = db.Column(db.String(20), default="")
    report_generated_at = db.Column(db.DateTime)
    findings_json = db.Column(db.Text, default="{}")
    signed_by = db.Column(db.String(120))
    signed_at = db.Column(db.DateTime)
    created_at = db.Column(db.DateTime, default=utcnow, nullable=False)

    images = db.relationship(
        "Image", backref="session", cascade="all, delete-orphan", lazy=True
    )

    @property
    def is_signed(self):
        return self.signed_at is not None


class Image(db.Model):
    __tablename__ = "image"

    id = db.Column(db.Integer, primary_key=True)
    session_id = db.Column(
        db.Integer, db.ForeignKey("exam_session.id"), nullable=False, index=True
    )
    original_name = db.Column(db.String(255), nullable=False)
    stored_name = db.Column(db.String(255), nullable=False)
    thumb_name = db.Column(db.String(255), nullable=False)
    width = db.Column(db.Integer)
    height = db.Column(db.Integer)
    img_format = db.Column(db.String(20))
    blur_score = db.Column(db.Float)
    exposure_mean = db.Column(db.Float)
    exposure_std = db.Column(db.Float)
    phash = db.Column(db.String(32))
    is_duplicate = db.Column(db.Boolean, default=False, nullable=False)
    quality_label = db.Column(db.String(20), default="unknown")
    quality_reasons = db.Column(db.String(255), default="")
    selected = db.Column(db.Boolean, default=False, nullable=False)
    created_at = db.Column(db.DateTime, default=utcnow, nullable=False)

    @property
    def reasons(self):
        return [r for r in (self.quality_reasons or "").split(",") if r]


class AuditEvent(db.Model):
    __tablename__ = "audit_event"

    id = db.Column(db.Integer, primary_key=True)
    action = db.Column(db.String(80), nullable=False)
    actor = db.Column(db.String(120), default="")
    entity = db.Column(db.String(80), default="")
    entity_id = db.Column(db.String(40), default="")
    detail = db.Column(db.Text, default="")
    created_at = db.Column(db.DateTime, default=utcnow, nullable=False)
