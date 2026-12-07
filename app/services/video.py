"""Decode video uploads into sampled image frames.

Uses the FFmpeg binary bundled by ``imageio-ffmpeg`` so there is no system-level
FFmpeg dependency. Sampling is time-based: one frame every ``interval_seconds``.
"""

import os
import subprocess

import imageio_ffmpeg

FRAME_PREFIX = "frame_"


def extract_frames(video_path, out_dir, interval_seconds, max_frames, timeout=300):
    """Extract frames from ``video_path`` into ``out_dir`` and return their paths."""
    if interval_seconds <= 0:
        interval_seconds = 1.0
    max_frames = max(1, int(max_frames))
    os.makedirs(out_dir, exist_ok=True)

    pattern = os.path.join(out_dir, f"{FRAME_PREFIX}%05d.jpg")
    command = [
        imageio_ffmpeg.get_ffmpeg_exe(),
        "-y",
        "-i",
        video_path,
        "-vf",
        f"fps=1/{interval_seconds}",
        "-frames:v",
        str(max_frames),
        "-q:v",
        "2",
        pattern,
    ]

    try:
        result = subprocess.run(
            command, check=False, capture_output=True, text=True, timeout=timeout
        )
    except subprocess.TimeoutExpired as exc:
        raise ValueError("Video processing timed out") from exc

    if result.returncode != 0:
        raise ValueError("Could not decode the video file")

    frames = sorted(
        os.path.join(out_dir, name)
        for name in os.listdir(out_dir)
        if name.startswith(FRAME_PREFIX) and name.endswith(".jpg")
    )
    if not frames:
        raise ValueError("No frames could be extracted from the video")
    return frames
