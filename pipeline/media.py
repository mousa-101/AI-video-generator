"""Restricted file adapters. No user-controlled shell expressions or network media."""

from __future__ import annotations
from functools import lru_cache
import json
import math
import os
from pathlib import Path
import re
import shutil
import subprocess
import sys
import wave
from backend.contracts import Problem

MODELS = Path(os.getenv("VIDEOAI_MODELS", "models")).resolve()
if os.name == "nt" and (MODELS / "ffmpeg-win" / "bin" / "ffmpeg.exe").is_file():
    os.environ["PATH"] = (
        str(MODELS / "ffmpeg-win" / "bin") + os.pathsep + os.environ["PATH"]
    )
MAX_BYTES = 128 * 1024 * 1024
KOKORO = ("kokoro-v1.0.int8.onnx", "voices-v1.0.bin")


def command(args, cwd=None, timeout=150):
    try:
        return subprocess.run(
            args,
            cwd=cwd,
            timeout=timeout,
            check=True,
            stdin=subprocess.DEVNULL,
            stdout=subprocess.PIPE,
            stderr=subprocess.PIPE,
        ).stdout
    except subprocess.TimeoutExpired as exc:
        raise TimeoutError("Media operation exceeded its time limit") from exc
    except FileNotFoundError as exc:
        raise Problem("Missing media tool. Install FFmpeg and FFprobe.", 503) from exc
    except subprocess.CalledProcessError as exc:
        raise Problem(
            f"{Path(str(args[0])).name} failed. Check local codecs, file or voice installation."
        ) from exc


def ff(*args, cwd=None):
    command(
        [
            "ffmpeg",
            "-hide_banner",
            "-v",
            "error",
            "-nostdin",
            "-y",
            "-threads",
            "2",
            "-filter_threads",
            "2",
            *args,
        ],
        cwd=cwd,
    )


def inspect(path: Path):
    data = json.loads(
        command(
            [
                "ffprobe",
                "-v",
                "error",
                "-protocol_whitelist",
                "file",
                "-format_whitelist",
                "mov,wav,png_pipe,jpeg_pipe",
                "-show_entries",
                "format=duration,format_name:stream=codec_type,codec_name,width,height,duration",
                "-of",
                "json",
                str(path.resolve()),
            ],
            timeout=16,
        )
    )
    streams = data.get("streams", [])
    fmt = data.get("format", {})
    video = next((s for s in streams if s["codec_type"] == "video"), None)
    name = fmt.get("format_name", "").split(",")[0]
    if name in ("png_pipe", "jpeg_pipe") and video:
        kind = "image"
    elif (
        name == "mov"
        and video
        and video["codec_name"] in ("h264", "mpeg4", "hevc", "av1")
    ):
        kind = "video"
    elif name == "wav" and any(s["codec_type"] == "audio" for s in streams):
        kind = "audio"
    else:
        raise Problem("Expected an MP4 clip, PNG, JPEG or WAV file")
    if video and not (
        0 < video.get("width", 0) <= 4096 and 0 < video.get("height", 0) <= 4096
    ):
        raise Problem("Invalid dimensions or media above 4096 pixels per axis")
    seconds = float(fmt.get("duration", 0))
    if kind != "image" and not (0 < seconds <= 300):
        raise Problem("Media duration must be above zero and no more than 300 seconds")
    return {"kind": kind, "duration_ms": round(seconds * 1000), "streams": streams}


@lru_cache
def supports(feature):
    if not shutil.which("ffmpeg"):
        return False
    return (
        feature
        in command(["ffmpeg", "-hide_banner", "-filters"])
        .decode(errors="ignore")
        .split()
    )


def narrate(text: str, path: Path, voice: str):
    """Return measured duration of a real local WAV. Blank narration uses PCM silence."""
    if voice == "off" or not text.strip():
        with wave.open(str(path), "wb") as wav:
            wav.setparams((1, 2, 24000, 0, "NONE", "not compressed"))
            wav.writeframes(bytes(4800))
        return 0
    if re.search(r"[\u0600-\u06ff]", text):
        raise Problem(
            "English speech only. Select voice off for Arabic or attach your own WAV."
        )
    if voice == "flite":
        if not supports("flite"):
            raise Problem(
                "Flite filter unavailable. Use Kokoro or disable narration.", 503
            )
        (path.parent / "speech.txt").write_text(text, encoding="utf-8")
        ff(
            "-f",
            "lavfi",
            "-i",
            "flite=textfile=speech.txt:voice=slt",
            "-ar",
            "24000",
            path.name,
            cwd=path.parent,
        )
    elif voice == "kokoro":
        if not all((MODELS / name).is_file() for name in KOKORO):
            raise Problem(
                "Kokoro assets are missing. Run the local asset installer.", 503
            )
        (path.parent / "speech.txt").write_text(text, encoding="utf-8")
        command(
            [
                sys.executable,
                str(Path(__file__).with_name("speak.py")),
                str(MODELS),
                str(path),
            ],
            timeout=120,
        )
    else:
        raise Problem("Unknown local voice")
    with wave.open(str(path), "rb") as wav:
        if not wav.getnframes():
            raise Problem("The speech engine returned empty audio")
        return math.ceil(wav.getnframes() * 1000 / wav.getframerate())


def normalize(clip, voice, dest, ratio, duration_ms, speech_ms):
    if speech_ms > duration_ms:
        raise Problem(
            f"Narration takes {speech_ms} ms. Shorten it or extend the scene and approve again."
        )
    width, height = {"16:9": (854, 480), "9:16": (480, 854), "1:1": (480, 480)}[ratio]
    scale = (
        f"scale={width}:{height}:force_original_aspect_ratio=decrease,"
        f"pad={width}:{height}:(ow-iw)/2:(oh-ih)/2,setsar=1,fps=24,"
        f"tpad=stop_mode=clone:stop_duration={duration_ms / 1000},format=yuv420p"
    )
    # A common mezzanine avoids encoder delay between the per-scene audio streams.
    ff(
        "-protocol_whitelist",
        "file",
        "-f",
        "mov",
        "-i",
        str(clip),
        "-i",
        str(voice),
        "-map",
        "0:v:0",
        "-map",
        "1:a:0",
        "-vf",
        scale,
        "-af",
        "aresample=48000,apad",
        "-t",
        str(duration_ms / 1000),
        "-c:v",
        "mpeg4",
        "-q:v",
        "3",
        "-threads",
        "2",
        "-c:a",
        "pcm_s16le",
        "-ac",
        "1",
        "-map_metadata",
        "-1",
        str(dest),
    )


def timestamp(ms):
    seconds, ms = divmod(ms, 1000)
    minutes, seconds = divmod(seconds, 60)
    return f"{minutes // 60:02}:{minutes % 60:02}:{seconds:02},{ms:03}"


def assemble(parts, captions, dest, aspect, total, caption_mode, audio=None):
    """Assemble normalized streams. Captions are literal text, never filter input."""
    folder = dest.parent
    files = []
    for i, p in enumerate(parts):
        name = f"part-{i}.mkv"
        try:
            os.link(p, folder / name)
        except OSError:
            shutil.copyfile(p, folder / name)
        files.append("file '" + name + "'")
    (folder / "clips.txt").write_text("\n".join(files) + "\n", encoding="ascii")
    srt = ""
    for n, (a, b, line) in enumerate(captions, 1):
        line = re.sub(r"[{}<>\\\x00-\x1f]", " ", line).strip()
        srt += f"{n}\n{timestamp(a)} --> {timestamp(b)}\n{line}\n\n"
    (folder / "captions.srt").write_text(srt, encoding="utf-8")
    args = ["-f", "concat", "-safe", "1", "-i", "clips.txt"]
    if audio:
        args += ["-protocol_whitelist", "file", "-f", "wav", "-i", str(audio)]
    if caption_mode == "soft":
        args += ["-f", "srt", "-i", "captions.srt"]
    args += ["-map", "0:v:0"]
    if audio:
        args += [
            "-filter_complex",
            "[1:a]volume=0.24[bg];[0:a][bg]amix=inputs=2:duration=first:normalize=0,alimiter=limit=0.95[mix]",
            "-map",
            "[mix]",
        ]
    else:
        args += ["-map", "0:a:0"]
    if caption_mode == "soft":
        args += [
            "-map",
            "2:0" if audio else "1:0",
            "-c:s",
            "mov_text",
            "-disposition:s:0",
            "default",
        ]
    if caption_mode == "burn":
        if not supports("subtitles"):
            raise Problem("FFmpeg requires libass for burned captions")
        args += ["-vf", "subtitles=captions.srt"]
    encoder = os.environ.get("VIDEOAI_ENCODER", "mpeg4")
    if encoder not in ("mpeg4", "h264_mf", "libx264"):
        raise Problem("Invalid encoder")
    args += [
        "-c:v",
        encoder,
        "-threads",
        "2",
        "-b:v",
        "2300k",
        "-pix_fmt",
        "yuv420p",
        "-c:a",
        "aac",
        "-ar",
        "48000",
        "-b:a",
        "128k",
        "-t",
        str(total / 1000),
        "-movflags",
        "+faststart",
        "-map_metadata",
        "-1",
        dest.name,
    ]
    ff(*args, cwd=folder)
    report = inspect(dest)
    kinds = {s["codec_type"] for s in report["streams"]}
    video = next((s for s in report["streams"] if s["codec_type"] == "video"), None)
    if (
        not video
        or (video["width"], video["height"])
        != {"16:9": (854, 480), "9:16": (480, 854), "1:1": (480, 480)}[aspect]
    ):
        raise Problem("Output aspect or resolution mismatch")
    expected = {"video", "audio"}
    if caption_mode == "soft":
        expected.add("subtitle")
    if not expected <= kinds or abs(report["duration_ms"] - total) > 100:
        raise Problem("Unexpected output streams or timing drift above 100 ms")
    for s in report["streams"]:
        if (
            s["codec_type"] in ("audio", "video")
            and abs(float(s.get("duration", "0")) * 1000 - total) > 100
        ):
            raise Problem("Stream timing drift above 100 ms")
    return report
