"""The only network operation for Wan is a separately invoked asset installer."""

import argparse
import hashlib
import json
import os
import shutil
import tempfile
import urllib.request
from functools import lru_cache
from pathlib import Path

FILES = json.loads(Path(__file__).with_name("wan.json").read_text("utf-8"))
GGUF = "umt5-xxl-encoder-Q8_0.gguf"
WAN = FILES["model_index.json"]["repo"]
REVISION = FILES["model_index.json"]["revision"]
IDENTITY = f"{REVISION}+{FILES[GGUF]['revision']}"
ROOT = Path(os.getenv("VIDEOAI_MODELS", "models")).resolve() / "wan"


@lru_cache(maxsize=64)
def verified(path, expected, size, modified, changed):
    with path.open("rb") as src:
        return hashlib.file_digest(src, "sha256").hexdigest() == expected


def check(root, name, full=True):
    spec = FILES[name]
    path = root / name
    info = path.stat()
    if info.st_size != spec["size"] or (
        full
        and not verified(
            path, spec["sha256"], info.st_size, info.st_mtime_ns, info.st_ctime_ns
        )
    ):
        raise ValueError(f"Asset integrity failed for {name}")


def verify(root=ROOT, full=True):
    for name in FILES:
        check(root, name, full)


def install(root, offline):
    root.mkdir(exist_ok=True, parents=True)
    need = sum(s["size"] for n, s in FILES.items() if not (root / n).exists())
    if not offline and shutil.disk_usage(root).free < need + 1024**3:
        raise ValueError(f"Allow {need / 1e9:.2f} GB for weights plus 1 GiB free")
    for name, spec in FILES.items():
        dest = root / name
        if not offline and not dest.exists():
            dest.parent.mkdir(exist_ok=True, parents=True)
            url = f"https://huggingface.co/{spec['repo']}/resolve/{spec['revision']}/{name}"
            print(f"Downloading {name} ({spec['size']:,} bytes)", flush=True)
            with tempfile.TemporaryDirectory(dir=root) as tmp:
                stage = Path(tmp) / name
                stage.parent.mkdir(exist_ok=True, parents=True)
                with (
                    urllib.request.urlopen(url, timeout=300) as src,
                    stage.open("wb") as dst,
                ):
                    if not src.geturl().startswith("https://"):
                        raise ValueError("HTTPS required")
                    while chunk := src.read(1024**2):
                        if dst.tell() + len(chunk) > spec["size"]:
                            raise ValueError("Unexpected file size")
                        dst.write(chunk)
                check(Path(tmp), name)
                os.replace(stage, dest)
        check(root, name)
        print(f"Verified {name}", flush=True)


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument(
        "--offline", action="store_true", help="Only verify the local files"
    )
    try:
        install(ROOT, parser.parse_args().offline)
    except (ValueError, OSError) as exc:
        raise SystemExit(f"Installation stopped: {exc}")
