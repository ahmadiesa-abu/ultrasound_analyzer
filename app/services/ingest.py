"""Ingest uploads: images, DICOM files, image ZIPs, and videos."""

import io
import os
import shutil
import uuid
import zipfile

from PIL import Image as PILImage
from werkzeug.utils import secure_filename

from . import dicom, quality, video

THUMB_SIZE = (320, 320)


def allowed_filename(name, allowed_extensions):
    if "." not in name:
        return False
    ext = name.rsplit(".", 1)[1].lower()
    return ext in allowed_extensions


def _extension(name):
    if "." not in name:
        return ""
    return name.rsplit(".", 1)[1].lower()


def iter_inputs(
    files,
    image_exts,
    video_exts,
    workdir,
    interval_seconds,
    max_frames,
):
    """Yield ``(original_name, stream)`` for every image found in the uploads.

    Images and image ZIPs pass through directly. DICOM files are decoded into
    PNG frames (one per image or multi-frame study). Videos are decoded into
    frames sampled every ``interval_seconds`` and yielded as JPEG image streams.
    All downstream processing is identical regardless of the original input type.
    """
    for incoming in files:
        if not incoming or not incoming.filename:
            continue
        name = secure_filename(incoming.filename)
        if not name:
            continue

        ext = _extension(name)
        if ext == "zip":
            for inner_name, stream in _iter_zip(incoming, image_exts):
                yield from _expand_image(inner_name, stream)
        elif ext in dicom.DICOM_EXTENSIONS:
            incoming.stream.seek(0)
            yield from dicom.iter_png_frames(incoming.stream.read(), name)
        elif ext in image_exts:
            yield name, incoming.stream
        elif ext in video_exts:
            yield from _iter_video(
                incoming, name, workdir, interval_seconds, max_frames
            )


def _expand_image(name, stream):
    if dicom.is_dicom(name):
        stream.seek(0)
        yield from dicom.iter_png_frames(stream.read(), name)
    else:
        yield name, stream


def _iter_zip(incoming, image_exts):
    try:
        incoming.stream.seek(0)
        archive = zipfile.ZipFile(io.BytesIO(incoming.stream.read()))
    except zipfile.BadZipFile:
        return
    for info in archive.infolist():
        if info.is_dir():
            continue
        inner_name = secure_filename(os.path.basename(info.filename))
        if inner_name and allowed_filename(inner_name, image_exts):
            yield inner_name, io.BytesIO(archive.read(info))


def _iter_video(incoming, name, workdir, interval_seconds, max_frames):
    stem = name.rsplit(".", 1)[0] or "video"
    ext = _extension(name) or "mp4"
    token = uuid.uuid4().hex[:8]
    video_path = os.path.join(workdir, f"{token}.{ext}")
    frame_dir = os.path.join(workdir, f"{token}_frames")

    incoming.stream.seek(0)
    with open(video_path, "wb") as handle:
        shutil.copyfileobj(incoming.stream, handle)

    for index, frame_path in enumerate(
        video.extract_frames(video_path, frame_dir, interval_seconds, max_frames),
        start=1,
    ):
        with open(frame_path, "rb") as handle:
            data = handle.read()
        yield f"{stem}_frame_{index:05d}.jpg", io.BytesIO(data)


def save_image(original_name, stream, session_id, storage_dir, cfg):
    """Persist one image and return a dict of model fields."""
    upload_dir = os.path.join(storage_dir, "uploads", str(session_id))
    thumb_dir = os.path.join(storage_dir, "thumbs", str(session_id))
    os.makedirs(upload_dir, exist_ok=True)
    os.makedirs(thumb_dir, exist_ok=True)

    ext = _extension(original_name) or "jpg"
    uid = uuid.uuid4().hex[:12]
    stored_name = f"{uid}.{ext}"
    thumb_name = f"{uid}.jpg"
    path = os.path.join(upload_dir, stored_name)

    stream.seek(0)
    data = stream.read()
    if not data:
        raise ValueError(f"Empty file: {original_name}")
    with open(path, "wb") as handle:
        handle.write(data)

    try:
        metrics = quality.analyze_image(path, cfg)
    except Exception as exc:  # surface a friendly error instead of a 500
        try:
            os.remove(path)
        except OSError:
            pass
        raise ValueError(f"Unreadable image: {original_name}") from exc

    with PILImage.open(path) as im:
        thumb = im.convert("RGB")
        thumb.thumbnail(THUMB_SIZE)
        thumb.save(os.path.join(thumb_dir, thumb_name), "JPEG", quality=85)

    fields = {
        "original_name": original_name,
        "stored_name": stored_name,
        "thumb_name": thumb_name,
    }
    fields.update(metrics)
    return fields
