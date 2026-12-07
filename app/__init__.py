import os

from flask import Flask, g
from sqlalchemy import inspect, text

from . import i18n
from .config import Config
from .extensions import db

_EXTRA_COLUMNS = {
    "report_text": "TEXT DEFAULT ''",
    "report_source": "VARCHAR(20) DEFAULT ''",
    "report_generated_at": "TIMESTAMP",
    "language": "VARCHAR(5) DEFAULT 'en'",
}


def _ensure_extra_columns():
    """Add columns to pre-existing databases created before them.

    ``db.create_all()`` only creates missing tables, so an existing SQLite file
    needs these columns added explicitly. This keeps upgrades in place without a
    migration framework for the prototype.
    """
    inspector = inspect(db.engine)
    if "exam_session" not in inspector.get_table_names():
        return
    existing = {column["name"] for column in inspector.get_columns("exam_session")}
    missing = {
        name: ddl for name, ddl in _EXTRA_COLUMNS.items() if name not in existing
    }
    if not missing:
        return
    with db.engine.begin() as conn:
        for name, ddl in missing.items():
            conn.execute(text(f"ALTER TABLE exam_session ADD COLUMN {name} {ddl}"))


def create_app(config_class=Config):
    app = Flask(__name__, instance_relative_config=True)
    app.config.from_object(config_class)

    os.makedirs(app.config["STORAGE_DIR"], exist_ok=True)

    db.init_app(app)

    from . import models  # noqa: F401

    with app.app_context():
        db.create_all()
        _ensure_extra_columns()

    from .blueprints.sessions import bp as sessions_bp

    app.register_blueprint(sessions_bp)

    @app.context_processor
    def inject_i18n():
        lang = i18n.normalize_language(getattr(g, "lang", None))
        return {
            "t": i18n.translate,
            "lang": lang,
            "dir": i18n.text_direction(lang),
            "languages": i18n.LANGUAGES,
        }

    return app
