"""Audio helpers shared by the mp3 and voice send modes."""

from __future__ import annotations

import asyncio
import shutil
from pathlib import Path

from astrbot.api import logger

MP3_SUFFIX = ".mp3"
"""Canonical suffix used by the mp3 send mode."""

DEFAULT_MP3_BITRATE = "192k"
"""Bitrate used when transcoding a non-mp3 source into mp3."""

_ffmpeg_cache: dict[str, str | None] = {}


def ffmpeg_path() -> str | None:
    """Locate the ffmpeg binary once per process.

    Returns:
        Absolute path to ffmpeg, or None when it is not installed.
    """
    if "path" not in _ffmpeg_cache:
        _ffmpeg_cache["path"] = shutil.which("ffmpeg")
    return _ffmpeg_cache["path"]


def is_mp3(path: Path) -> bool:
    """Check whether a file already carries the mp3 suffix.

    Args:
        path: Audio file to inspect.

    Returns:
        Whether the file name ends with .mp3.
    """
    return Path(path).suffix.lower() == MP3_SUFFIX


async def to_mp3(path: Path, *, bitrate: str = DEFAULT_MP3_BITRATE) -> Path:
    """Convert an audio file to mp3 when needed.

    Args:
        path: Existing audio file downloaded from a music source.
        bitrate: Target bitrate passed to ffmpeg.

    Returns:
        Path of an mp3 file. The original path is returned when the file is
        already mp3 or when transcoding is impossible, so callers can always
        send the result with its own suffix.
    """
    path = Path(path)
    if is_mp3(path) or not path.is_file():
        return path

    ffmpeg = ffmpeg_path()
    if ffmpeg is None:
        logger.warning("ffmpeg 不可用，mp3 模式将按原始格式发送")
        return path

    target = path.with_suffix(MP3_SUFFIX)
    process = await asyncio.create_subprocess_exec(
        ffmpeg,
        "-hide_banner",
        "-loglevel",
        "error",
        "-y",
        "-i",
        str(path),
        "-vn",
        "-acodec",
        "libmp3lame",
        "-b:a",
        bitrate,
        str(target),
        stdout=asyncio.subprocess.DEVNULL,
        stderr=asyncio.subprocess.PIPE,
    )
    _, stderr = await process.communicate()
    if process.returncode != 0 or not target.is_file():
        logger.warning(
            f"mp3 转码失败，按原始格式发送: {stderr.decode(errors='ignore')[:200]}"
        )
        target.unlink(missing_ok=True)
        return path
    logger.debug(f"mp3 转码完成：{target}")
    return target


def audio_file_name(name: str, artist: str, path: Path) -> str:
    """Build the display file name for a local audio file.

    Args:
        name: Song title.
        artist: Song artist, may be empty.
        path: Local audio file whose suffix is kept.

    Returns:
        A file name ending with the actual audio suffix.
    """
    base = "_".join(part.strip() for part in (name, artist) if part and part.strip())
    if not base:
        base = Path(path).stem
    return f"{base}{Path(path).suffix or MP3_SUFFIX}"


def mp3_file_name(name: str, artist: str) -> str:
    """Build a forced .mp3 display name for URL based sending.

    Args:
        name: Song title.
        artist: Song artist, may be empty.

    Returns:
        A file name ending with .mp3.
    """
    base = "_".join(part.strip() for part in (name, artist) if part and part.strip())
    return f"{base or 'audio'}{MP3_SUFFIX}"
