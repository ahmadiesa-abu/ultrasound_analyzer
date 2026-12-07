"""Seed a demo session with synthetic images so the MVP is immediately explorable.

Usage:
    python scripts/seed_demo.py
"""

import io
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from PIL import Image as PILImage
from PIL import ImageDraw, ImageFilter

from app import create_app
from app.extensions import db
from app.models import ExamSession, Image
from app.services import analysis, ingest


def make_image(seed, blur=False):
    im = PILImage.new("RGB", (320, 240), (28, 30, 34))
    draw = ImageDraw.Draw(im)
    for i in range(28):
        x = (seed * 17 + i * 13) % 250 + 20
        y = (seed * 29 + i * 9) % 180 + 20
        draw.ellipse([x, y, x + 40, y + 40], fill=(210, 190, 165))
    if blur:
        im = im.filter(ImageFilter.GaussianBlur(8))
    buf = io.BytesIO()
    im.save(buf, "PNG")
    buf.seek(0)
    return buf


def main():
    app = create_app()
    with app.app_context():
        cfg = analysis.config_from(app.config)

        session = ExamSession(
            patient_ref="DEMO-001",
            operator="Demo Clinician",
            exam_type="demo",
        )
        db.session.add(session)
        db.session.commit()

        plans = [
            (0, False),
            (0, False),  # intentional duplicate of the first image
            (1, False),
            (2, False),
            (3, False),
            (4, True),  # intentionally blurry
        ]
        for index, (seed, blur) in enumerate(plans):
            stream = make_image(seed, blur=blur)
            fields = ingest.save_image(
                f"demo_{index:02d}.png",
                stream,
                session.id,
                app.config["STORAGE_DIR"],
                cfg,
            )
            db.session.add(Image(session_id=session.id, **fields))
        db.session.commit()

        analysis.run_session_analysis(session, cfg)
        db.session.commit()

        print(f"Seeded demo session #{session.id} with {len(session.images)} images.")
        print("Run the app and open it from the home page.")


if __name__ == "__main__":
    main()
