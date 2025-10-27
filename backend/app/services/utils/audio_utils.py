"""Audio file utilities for speech services.

Contains helpers to inspect audio file properties for logging and validation.
"""

from __future__ import annotations

import datetime
import hashlib
import os
import re
import subprocess
from pathlib import Path
from typing import Dict, Optional

from app.core.logging import get_logger

logger = get_logger(__name__)


def get_audio_file_properties(audio_path: str) -> Dict[str, Optional[object]]:
    """Read basic properties of an audio file and log them at DEBUG level.

    Returns a dict with keys: file_exists, file_name, file_suffix, file_size.
    """
    try:
        audio_file = Path(audio_path)
        file_exists = audio_file.exists()
        file_size = audio_file.stat().st_size if file_exists else None
        file_name = audio_file.name
        file_suffix = audio_file.suffix
        props: Dict[str, Optional[object]] = {
            "file_exists": file_exists,
            "file_name": file_name,
            "file_suffix": file_suffix,
            "file_size": file_size,
            "duration_seconds": None,
            "duration_ms": None,
            "sample_rate": None,
            "channels": None,
            "bit_depth": None,
            "num_frames": None,
            "bitrate_kbps": None,
            "codec": None,
            "format": None,
            "last_modified": None,
            "file_hash": None,
        }

        if not file_exists:
            return props

        # last modified timestamp
        try:
            mtime = audio_file.stat().st_mtime
            props["last_modified"] = datetime.datetime.fromtimestamp(
                mtime
            ).isoformat()
        except Exception:
            props["last_modified"] = None

        # Compute SHA256 hash (streamed)
        try:
            h = hashlib.sha256()
            with audio_file.open("rb") as fh:
                for chunk in iter(lambda: fh.read(8192), b""):
                    h.update(chunk)
            props["file_hash"] = h.hexdigest()
        except Exception:
            props["file_hash"] = None

        # Use ffmpeg to probe audio file info (ffmpeg prints info to stderr)
        try:
            proc = subprocess.run(
                ["ffmpeg", "-hide_banner", "-i", str(audio_file)],
                stdout=subprocess.PIPE,
                stderr=subprocess.PIPE,
                text=True,
                check=False,
            )
            info = proc.stderr or proc.stdout or ""

            # Duration: 00:00:05.32
            m = re.search(r"Duration:\s*(\d+):(\d+):(\d+\.\d+)", info)
            if m:
                hours = int(m.group(1))
                minutes = int(m.group(2))
                seconds = float(m.group(3))
                duration_seconds = hours * 3600 + minutes * 60 + seconds
                props["duration_seconds"] = duration_seconds
                props["duration_ms"] = int(duration_seconds * 1000)

            # Bitrate
            m = re.search(r"bitrate:\s*(\d+)\s*kb/s", info)
            if m:
                props["bitrate_kbps"] = int(m.group(1))

            # Codec and stream info
            # Audio stream line often contains: Audio: <codec>, <sample_rate> Hz, <channels>, <fmt>
            m = re.search(
                r"Audio:\s*([^,\s]+).*?(\d+)\s*Hz.*?(mono|stereo|[0-9]+ channels)?(.*)",
                info,
                re.IGNORECASE | re.DOTALL,
            )
            if m:
                codec = m.group(1)
                sample_rate = int(m.group(2)) if m.group(2).isdigit() else None
                channels_raw = m.group(3)
                rest = m.group(4) or ""

                props["codec"] = codec
                props["sample_rate"] = sample_rate

                # channels
                if channels_raw:
                    if channels_raw.lower() == "stereo":
                        props["channels"] = 2
                    elif channels_raw.lower() == "mono":
                        props["channels"] = 1
                    else:
                        try:
                            props["channels"] = int(
                                re.search(r"(\d+)", channels_raw).group(1)
                            )
                        except Exception:
                            props["channels"] = None

                # Fallbacks: search global info for 'stereo'/'mono' or 'N channels'
                if props.get("channels") is None:
                    m2 = re.search(r"(stereo|mono)", info, re.IGNORECASE)
                    if m2:
                        props["channels"] = (
                            2 if m2.group(1).lower() == "stereo" else 1
                        )
                    else:
                        m3 = re.search(
                            r"(\d+)\s+channels", info, re.IGNORECASE
                        )
                        if m3:
                            try:
                                props["channels"] = int(m3.group(1))
                            except Exception:
                                props["channels"] = None

                # try to detect bit depth from format tokens (s16, s32, s24, u8, flt)
                bit_depth = None
                if re.search(r"s16", rest, re.IGNORECASE) or re.search(
                    r"pcm_s16", info, re.IGNORECASE
                ):
                    bit_depth = 16
                elif re.search(r"s24", rest, re.IGNORECASE) or re.search(
                    r"pcm_s24", info, re.IGNORECASE
                ):
                    bit_depth = 24
                elif re.search(r"s32", rest, re.IGNORECASE) or re.search(
                    r"pcm_s32", info, re.IGNORECASE
                ):
                    bit_depth = 32
                elif re.search(r"u8", rest, re.IGNORECASE) or re.search(
                    r"pcm_u8", info, re.IGNORECASE
                ):
                    bit_depth = 8
                elif re.search(r"flt", rest, re.IGNORECASE) or re.search(
                    r"float", rest, re.IGNORECASE
                ):
                    bit_depth = 32

                props["bit_depth"] = bit_depth

            # Try to get container/format from first line like: Input #0, wav, from 'file.wav':
            m = re.search(
                r"Input #\d+,\s*([^,]+),\s*from\s+'?\"?([^'\"]+)\"?'?:", info
            )
            if m:
                props["format"] = m.group(1)

            # Approximate num_frames = duration_seconds * sample_rate
            try:
                if (
                    props.get("duration_seconds") is not None
                    and props.get("sample_rate") is not None
                ):
                    props["num_frames"] = int(
                        props["duration_seconds"] * props["sample_rate"]
                    )
            except Exception:
                props["num_frames"] = None

        except FileNotFoundError:
            # ffmpeg not installed / not in PATH
            logger.debug(
                "ffmpeg not found in PATH; skipping ffmpeg-based probes"
            )
        except Exception:
            logger.exception("Failed to probe audio file with ffmpeg")

        return props
    except Exception:
        logger.exception(
            "Failed to read audio file properties", audio_path=audio_path
        )
        return {
            "file_exists": False,
            "file_name": None,
            "file_suffix": None,
            "file_size": None,
        }


def optimize_audio_for_transcription(
    src_path: str,
    dst_path: str,
    sample_rate: int = 16000,
    bitrate_k: int = 64,
    codec: str = "libopus",
) -> bool:
    """Optimize audio for transcription and compress to OGG (libopus) by default.

    - Converts audio to mono
    - Resamples to `sample_rate` Hz (default 16000)
    - Encodes using `codec` (default libopus) with target bitrate `bitrate_k` kbps
    - Outputs an OGG container when `codec` is libopus (dst_path should end with .ogg)

    Returns True on success, False otherwise.
    """
    # keep synchronous compatibility: this function remains synchronous for callers
    # that prefer it. For async usage prefer `async_optimize_audio_for_transcription`.
    try:
        src = str(src_path)
        dst = str(dst_path)

        # Build ffmpeg command: overwrite (-y), quiet banner, input, force mono, resample,
        # set codec and bitrate. For libopus we recommend VBR, but we'll set a target bitrate.
        cmd = [
            "ffmpeg",
            "-hide_banner",
            "-y",
            "-i",
            src,
            "-ac",
            "1",
            "-ar",
            str(sample_rate),
            "-c:a",
            codec,
            "-b:a",
            f"{bitrate_k}k",
            dst,
        ]

        proc = subprocess.run(
            cmd, stdout=subprocess.PIPE, stderr=subprocess.PIPE, text=True
        )
        if proc.returncode != 0:
            logger.debug(
                "ffmpeg optimize failed",
                cmd=" ".join(cmd),
                stdout=proc.stdout,
                stderr=proc.stderr,
            )
            return False
        return True
    except FileNotFoundError:
        logger.debug("ffmpeg not found in PATH; cannot optimize audio")
        return False
    except Exception:
        logger.exception("Unexpected error while optimizing audio file")
        return False


async def async_optimize_audio_for_transcription(
    src_path: str,
    dst_path: str,
    sample_rate: int = 16000,
    bitrate_k: int = 64,
    codec: str = "libopus",
) -> bool:
    """Asynchronous variant of optimize_audio_for_transcription using asyncio subprocess.

    Returns True on success, False otherwise. Non-blocking for the event loop.
    """
    import asyncio

    src = str(src_path)
    dst = str(dst_path)

    cmd = [
        "ffmpeg",
        "-hide_banner",
        "-y",
        "-i",
        src,
        "-ac",
        "1",
        "-ar",
        str(sample_rate),
        "-c:a",
        codec,
        "-b:a",
        f"{bitrate_k}k",
        dst,
    ]

    try:
        proc = await asyncio.create_subprocess_exec(
            *cmd,
            stdout=asyncio.subprocess.PIPE,
            stderr=asyncio.subprocess.PIPE,
        )
        stdout, stderr = await proc.communicate()
        if proc.returncode != 0:
            logger.debug(
                "ffmpeg optimize failed",
                cmd=" ".join(cmd),
                stdout=(
                    stdout.decode()
                    if isinstance(stdout, (bytes, bytearray))
                    else stdout
                ),
                stderr=(
                    stderr.decode()
                    if isinstance(stderr, (bytes, bytearray))
                    else stderr
                ),
            )
            return False
        return True
    except FileNotFoundError:
        logger.debug("ffmpeg not found in PATH; cannot optimize audio (async)")
        return False
    except Exception:
        logger.exception(
            "Unexpected error while optimizing audio file (async)"
        )
        return False
