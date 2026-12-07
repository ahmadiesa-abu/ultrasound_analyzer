import io
import subprocess

import imageio_ffmpeg
from PIL import Image, ImageDraw

from app.extensions import db
from app.models import ExamSession


def _create_session(client):
    response = client.post(
        "/sessions/new",
        data={"patient_ref": "PT-VID", "operator": "Dr. Video", "exam_type": "demo"},
    )
    assert response.status_code == 302
    return int(response.headers["Location"].rstrip("/").split("/")[-1])


def _make_video(tmp_path):
    src = tmp_path / "src"
    src.mkdir()
    for i in range(6):
        im = Image.new("RGB", (160, 120), (20, 22, 26))
        draw = ImageDraw.Draw(im)
        draw.ellipse([10 + i * 15, 20, 70 + i * 15, 80], fill=(220, 200, 170))
        im.save(src / f"f{i:02d}.png")

    out = tmp_path / "clip.mp4"
    subprocess.run(
        [
            imageio_ffmpeg.get_ffmpeg_exe(),
            "-y",
            "-framerate",
            "2",
            "-i",
            str(src / "f%02d.png"),
            "-c:v",
            "libx264",
            "-pix_fmt",
            "yuv420p",
            str(out),
            "-loglevel",
            "error",
        ],
        check=True,
    )
    return out.read_bytes()


def test_video_upload_extracts_frames(client, app, tmp_path):
    session_id = _create_session(client)
    video_bytes = _make_video(tmp_path)

    response = client.post(
        f"/sessions/{session_id}/upload",
        data={
            "files": (io.BytesIO(video_bytes), "clip.mp4"),
            "interval": "1",
        },
        content_type="multipart/form-data",
        follow_redirects=True,
    )
    assert response.status_code == 200

    with app.app_context():
        session = db.session.get(ExamSession, session_id)
        assert len(session.images) >= 1
        assert all(
            img.original_name.startswith("clip_frame_") for img in session.images
        )
        assert session.findings_json not in ("", "{}")
