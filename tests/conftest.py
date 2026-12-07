import io

import pytest
from PIL import Image, ImageDraw, ImageFilter

from app import create_app
from app.config import Config


@pytest.fixture
def app(tmp_path):
    class TestConfig(Config):
        TESTING = True
        SECRET_KEY = "test-secret"
        SQLALCHEMY_DATABASE_URI = f"sqlite:///{tmp_path / 'test.db'}"
        STORAGE_DIR = str(tmp_path / "storage")
        MAX_KEYFRAMES = 5
        LLM_ENABLED = False

    return create_app(TestConfig)


@pytest.fixture
def client(app):
    return app.test_client()


def make_image(seed, blur=False):
    im = Image.new("RGB", (256, 256), (28, 30, 34))
    draw = ImageDraw.Draw(im)
    for i in range(24):
        x = (seed * 17 + i * 11) % 200 + 20
        y = (seed * 29 + i * 7) % 200 + 20
        draw.ellipse([x, y, x + 34, y + 34], fill=(210, 190, 165))
    if blur:
        im = im.filter(ImageFilter.GaussianBlur(8))
    buf = io.BytesIO()
    im.save(buf, "PNG")
    buf.seek(0)
    return buf
