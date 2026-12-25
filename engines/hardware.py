"""Query actual free memory. Host policy, never a network payload, opts into CPU inference."""

import importlib.util
import json
import os
import shutil
import subprocess
import sys
from pathlib import Path

import psutil

from engines import weights
from pipeline import media


def gpu():
    if not importlib.util.find_spec("torch"):
        return {}
    try:
        result = subprocess.run(
            [sys.executable, "-m", "engines.hardware"],
            capture_output=True,
            check=True,
            timeout=45,
            text=True,
        )
        return json.loads(result.stdout)
    except (OSError, subprocess.SubprocessError, ValueError):
        return {}


def select(mode, ram, disk, vram):
    if mode == "off":
        return None, "Wan is disabled on this host"
    if disk < 1024:
        return None, "Keep 1 GiB of scratch space free"
    if ram < 7600:
        return None, "Less than 7600 MiB of host memory available"
    if mode in ("cpu-check", "cpu"):
        return mode, None
    if mode != "auto":
        return None, "Invalid VIDEOAI_WAN_MODE on host"
    if vram >= 12288:
        return "cuda", None
    if vram >= 4096:
        return "low", None
    return (
        None,
        "No compatible CUDA device with 4 GiB free. Use a paired host or approve Track A.",
    )


def probe(home=None):
    mode = os.environ.get("VIDEOAI_WAN_MODE", "auto")
    available = psutil.virtual_memory().available // 2**20
    drive = Path(home or os.environ.get("VIDEOAI_HOME", "state")).resolve()
    while not drive.exists():
        drive = drive.parent
    free = shutil.disk_usage(drive).free // 2**20
    device = gpu() if mode == "auto" else {}
    profile, reason = select(mode, available, free, device.get("free_mib", 0))
    try:
        weights.verify(full=False)
        files = True
    except OSError:
        files = False
    except ValueError:
        files = False
        reason = "Wan model size mismatch. Run the offline verifier."
    packages = all(
        importlib.util.find_spec(dep) is not None
        for dep in (
            "torch",
            "diffusers",
            "transformers",
            "gguf",
            "safetensors",
            "accelerate",
            "ftfy",
            "sentencepiece",
        )
    )
    tools = bool(shutil.which("ffmpeg") and shutil.which("ffprobe"))
    if not reason and not tools:
        reason = "Install FFmpeg and ffprobe"
    if not reason and not (files and packages):
        reason = "Install the optional video packages and verify the Wan weights"
    return {
        "ram_free_mib": available,
        "scratch_free_mib": free,
        "cuda": device,
        "mode": mode,
        "profile": profile if not reason else None,
        "reason": reason,
        "wan_files_sized": files,
        "video_packages": packages,
        "timeline": tools and media.supports("ass"),
    }


if __name__ == "__main__":
    import torch

    result = {}
    if torch.cuda.is_available():
        free, total = torch.cuda.mem_get_info(0)
        result = {
            "name": torch.cuda.get_device_name(0),
            "free_mib": free // 2**20,
            "total_mib": total // 2**20,
        }
    print(json.dumps(result))
