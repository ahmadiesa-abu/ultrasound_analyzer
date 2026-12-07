"""Image quality metrics: blur, exposure/contrast, and perceptual hashing.

Pure Pillow implementation so the MVP keeps a small, Python-only dependency set.
"""

from PIL import Image, ImageFilter, ImageStat

_LAPLACIAN = (0, 1, 0, 1, -4, 1, 0, 1, 0)


def _dhash(img, hash_size=8):
    """Difference hash as a 64-bit binary string."""
    small = img.convert("L").resize((hash_size + 1, hash_size), Image.LANCZOS)
    pixels = small.tobytes()
    bits = []
    for row in range(hash_size):
        base = row * (hash_size + 1)
        for col in range(hash_size):
            bits.append("1" if pixels[base + col] > pixels[base + col + 1] else "0")
    return "".join(bits)


def _to_hex(bits):
    return format(int(bits, 2), "016x")


def hamming_distance(hex_a, hex_b):
    """Number of differing bits between two 64-bit hex hashes."""
    try:
        return (int(hex_a, 16) ^ int(hex_b, 16)).bit_count()
    except (TypeError, ValueError):
        return 64


def analyze_image(path, cfg):
    """Return quality metrics for the image at ``path``.

    ``cfg`` is a mapping of threshold values (and is only used for labeling).
    """
    with Image.open(path) as im:
        im.load()
        width, height = im.size
        img_format = im.format or ""
        gray = im.convert("L")

        stat = ImageStat.Stat(gray)
        exposure_mean = stat.mean[0]
        exposure_std = stat.stddev[0]

        laplacian = gray.filter(
            ImageFilter.Kernel((3, 3), _LAPLACIAN, scale=1, offset=0)
        )
        blur_score = ImageStat.Stat(laplacian).var[0]

        phash = _to_hex(_dhash(im))

    label, reasons = _classify(blur_score, exposure_mean, exposure_std, cfg)
    return {
        "width": width,
        "height": height,
        "img_format": img_format,
        "blur_score": round(float(blur_score), 2),
        "exposure_mean": round(float(exposure_mean), 2),
        "exposure_std": round(float(exposure_std), 2),
        "phash": phash,
        "quality_label": label,
        "quality_reasons": ",".join(reasons),
    }


def _classify(blur_score, exposure_mean, exposure_std, cfg):
    reasons = []
    if blur_score < cfg["BLUR_THRESHOLD"]:
        reasons.append("blurry")
    if exposure_mean < cfg["EXPOSURE_LOW"]:
        reasons.append("too_dark")
    if exposure_mean > cfg["EXPOSURE_HIGH"]:
        reasons.append("too_bright")
    if exposure_std < cfg["CONTRAST_MIN"]:
        reasons.append("low_contrast")

    if not reasons:
        return "good", []
    if len(reasons) == 1:
        return "fair", reasons
    return "poor", reasons
