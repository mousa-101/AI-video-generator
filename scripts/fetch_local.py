"""Fetch only the named public assets, verify each digest, never execute a download."""

import argparse
import hashlib
from pathlib import Path
import platform
import tempfile
import urllib.request
import zipfile
import os

QWEN = "https://huggingface.co/Qwen/Qwen2.5-1.5B-Instruct-GGUF/resolve/91cad51170dc346986eccefdc2dd33a9da36ead9/"
LLAMA = "https://github.com/ggml-org/llama.cpp/releases/download/b13707/"
VOICE = (
    "https://github.com/thewh1teagle/kokoro-onnx/releases/download/model-files-v1.0/"
)
ASSETS = {
    "ffmpeg-win.zip": (
        "https://github.com/FFmpeg-Builds/FFmpeg-Builds/releases/download/"
        "autobuild-2026-12-24-14-01/ffmpeg-n8.1.4-45-gf8dfad3613-win64-lgpl-shared-8.1.zip",
        81717263,
        "728142245d1275ef2276c6dbc4274a163590655610c3d432adad2837a775bca9",
    ),
    "qwen.gguf": (
        QWEN + "qwen2.5-1.5b-instruct-q4_k_m.gguf",
        1117320736,
        "6a1a2eb6d15622bf3c96857206351ba97e1af16c30d7a74ee38970e434e9407e",
    ),
    "kokoro-v1.0.int8.onnx": (
        VOICE + "kokoro-v1.0.int8.onnx",
        92361271,
        "6e742170d309016e5891a994e1ce1559c702a2ccd0075e67ef7157974f6406cb",
    ),
    "voices-v1.0.bin": (
        VOICE + "voices-v1.0.bin",
        28214398,
        "bca610b8308e8d99f32e6fe4197e7ec01679264efed0cac9140fe9c29f1fbf7d",
    ),
    "llama-win.zip": (
        LLAMA + "llama-b13707-bin-win-cpu-x64.zip",
        27791408,
        "43df854f2eff4a4e9ab902e8dd3a1c99876b62c6ac0b9e0337f3323d512816a8",
    ),
    "llama-linux.tar.gz": (
        LLAMA + "llama-b13707-bin-ubuntu-x64.tar.gz",
        24832814,
        "151e03696c365142e7210a119fc986fedb47c9821c2f014b9695bbc52ff30f5b",
    ),
}


def verify(path, size, expected):
    if path.stat().st_size != size:
        raise ValueError(f"Size mismatch: {path.name}")
    with path.open("rb") as src:
        if hashlib.file_digest(src, "sha256").hexdigest() != expected:
            raise ValueError(f"SHA256 mismatch: {path.name}")


def install(folder, name, offline=False):
    url, size, h = ASSETS[name]
    path = folder / name
    if not path.exists() and not offline:
        print(f"Downloading {name} ({size:,} bytes)", flush=True)
        with tempfile.TemporaryDirectory(dir=folder) as tmp:
            stage = Path(tmp) / name
            with (
                urllib.request.urlopen(url, timeout=180) as response,
                stage.open("wb") as out,
            ):
                if not response.geturl().startswith("https://"):
                    raise ValueError("HTTPS required")
                while chunk := response.read(1024 * 1024):
                    if out.tell() + len(chunk) > size:
                        raise ValueError(f"Unexpected asset size: {name}")
                    out.write(chunk)
            verify(stage, size, h)
            os.replace(stage, path)
    verify(path, size, h)
    print(f"Verified {name}", flush=True)
    return path


def main():
    p = argparse.ArgumentParser()
    p.add_argument(
        "--folder", type=Path, default=Path(os.getenv("VIDEOAI_MODELS", "models"))
    )
    p.add_argument("--voice", action="store_true")
    p.add_argument("--server", action="store_true")
    p.add_argument("--ffmpeg-win", action="store_true")
    p.add_argument("--offline", action="store_true")
    args = p.parse_args()
    args.folder.mkdir(parents=True, exist_ok=True)
    install(args.folder, "qwen.gguf", args.offline)
    if args.voice:
        for name in ["kokoro-v1.0.int8.onnx", "voices-v1.0.bin"]:
            install(args.folder, name, args.offline)
    if args.ffmpeg_win:
        path = install(args.folder, "ffmpeg-win.zip", args.offline)
        dest = args.folder / "ffmpeg-win"
        if not dest.exists():
            with tempfile.TemporaryDirectory(dir=args.folder) as tmp:
                folder = Path(tmp) / "ff"
                with zipfile.ZipFile(path) as archive:
                    archive.extractall(folder)
                folders = list(folder.glob("*/bin/ffmpeg.exe"))
                if (
                    len(folders) != 1
                    or not folders[0].with_name("ffprobe.exe").is_file()
                ):
                    raise SystemExit("Expected FFmpeg tools are missing")
                folders[0].parent.parent.rename(dest)
    if args.server:
        if platform.machine().lower() not in (
            "x86_64",
            "amd64",
        ) or platform.system() not in ("Linux", "Windows"):
            raise SystemExit("Install a native llama-server for this platform.")
        windows = os.name == "nt"
        path = install(
            args.folder,
            "llama-win.zip" if windows else "llama-linux.tar.gz",
            args.offline,
        )
        dest = args.folder / "llama-b13707"
        if not dest.exists():
            with tempfile.TemporaryDirectory(dir=args.folder) as tmp:
                folder = Path(tmp) / "runtime"
                if windows:
                    with zipfile.ZipFile(path) as archive:
                        archive.extractall(folder)
                else:
                    import tarfile

                    with tarfile.open(path) as archive:
                        archive.extractall(folder, filter="data")
                if not list(
                    folder.rglob("llama-server.exe" if windows else "llama-server")
                ):
                    raise SystemExit("Missing llama-server executable")
                folder.rename(dest)
        print(f"Server folder: {dest}")


if __name__ == "__main__":
    main()
