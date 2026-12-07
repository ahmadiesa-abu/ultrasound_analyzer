"""Decode DICOM (.dcm/.dicom) pixel data into displayable PNG frames."""

import io
import logging

import numpy as np
import pydicom
from PIL import Image
from pydicom.pixels import convert_color_space, pixel_array

_LOGGER = logging.getLogger(__name__)

DICOM_EXTENSIONS = frozenset({"dcm", "dicom"})


def is_dicom(name):
    if "." not in name:
        return False
    return name.rsplit(".", 1)[1].lower() in DICOM_EXTENSIONS


def iter_png_frames(data, name):
    """Yield ``(filename, stream)`` PNG frames for a DICOM file.

    Multi-frame studies are split into numbered frames so the rest of the
    pipeline can treat them like a video or an image set. Unreadable files
    yield an empty stream so the caller reports a friendly per-file error.
    """
    try:
        dataset = pydicom.dcmread(io.BytesIO(data), force=True)
    except Exception:
        _LOGGER.warning("Unable to read DICOM %s", name, exc_info=True)
        yield name, io.BytesIO(b"")
        return

    frame_count = _frame_count(dataset)
    stem = name.rsplit(".", 1)[0] or "image"
    yielded = False

    for index in range(frame_count):
        try:
            image = _frame_image(dataset, index if frame_count > 1 else None)
        except Exception:
            _LOGGER.warning(
                "Unable to decode DICOM frame %s[%d]", name, index, exc_info=True
            )
            continue

        buffer = io.BytesIO()
        image.save(buffer, "PNG")
        buffer.seek(0)
        if frame_count == 1:
            yield f"{stem}.png", buffer
        else:
            yield f"{stem}_frame_{index + 1:05d}.png", buffer
        yielded = True

    if not yielded:
        yield name, io.BytesIO(b"")


def _frame_count(dataset):
    try:
        return max(1, int(getattr(dataset, "NumberOfFrames", 1) or 1))
    except (TypeError, ValueError):
        return 1


def _frame_image(dataset, index):
    if index is None:
        array = pixel_array(dataset)
    else:
        array = pixel_array(dataset, index=index)

    photometric = str(getattr(dataset, "PhotometricInterpretation", "") or "").upper()
    image_array = _to_uint8(array)

    if image_array.ndim == 2:
        if photometric == "MONOCHROME1":
            image_array = 255 - image_array
        return Image.fromarray(image_array, mode="L")

    if image_array.ndim == 3 and image_array.shape[-1] in (3, 4):
        if image_array.shape[-1] == 4:
            image_array = image_array[..., :3]
        if photometric.startswith("YBR"):
            try:
                image_array = convert_color_space(image_array, photometric, "RGB")
            except Exception:  # noqa: BLE001 - fall back to stored values
                _LOGGER.debug("Unable to convert %s to RGB", photometric)
        return Image.fromarray(image_array, mode="RGB")

    raise ValueError(f"Unsupported DICOM pixel shape: {image_array.shape}")


def _to_uint8(array):
    data = np.asarray(array)
    if data.size == 0:
        return data.astype(np.uint8)
    if data.dtype == np.uint8:
        return data

    data = np.nan_to_num(data.astype(np.float64))
    low = float(data.min())
    high = float(data.max())
    if high <= low:
        fill = 0 if high == 0 else 128
        return np.full(data.shape, fill, dtype=np.uint8)

    scaled = (data - low) * (255.0 / (high - low))
    return np.clip(scaled, 0, 255).round().astype(np.uint8)
