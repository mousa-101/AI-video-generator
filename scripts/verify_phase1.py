"""Check the Phase 1 Git index without installing packages or loading models."""
from __future__ import annotations

import os
from pathlib import Path
import re
import subprocess
import sys
from urllib.parse import unquote, urlsplit

ROOT = Path(__file__).resolve().parents[1]
DIRECTORIES = ("backend", "skills", "pipeline", "engines", "app_ui", "report", "scripts")
REQUIRED = {
    ".gitignore", ".gitattributes", "LICENSE", "README.md", "THIRD_PARTY_LICENSES.md",
    "docs/ARCHITECTURE.md", "docs/ACCEPTANCE.md", "docs/HARDWARE.md", "docs/GIT.md",
    "scripts/verify_phase1.py", *(f"{directory}/README.md" for directory in DIRECTORIES),
}
EXCLUDED = (
    ".env", "backend/.env.local", "secrets/client.json", "credentials_test.json",
    "app_ui/android/release.jks", "app_ui/android/key.properties", "certs/device.pem",
    "private/course.docx", "model.gguf", "assets/wan.safetensors", "weights/voice.pt",
    "models/model.json", "draft.mp4", "capture.wav", "state/main.sqlite-wal",
    "FlashDrive_Release/README_OFFLINE_SETUP.txt", "build/output.exe", "client.apk",
    "backend/.venv/pyvenv.cfg", "app_ui/.dart_tool/package_config.json",
)


def git(*args: str, data: bytes | None = None, codes: tuple[int, ...] = (0,)) -> bytes:
    result = subprocess.run(
        ["git", *args], cwd=ROOT, input=data, stdout=subprocess.PIPE, stderr=subprocess.PIPE
    )
    if result.returncode not in codes:
        raise RuntimeError(result.stderr.decode(errors="replace").strip() or "Git check failed")
    return result.stdout


def ignored(paths: set[str]) -> set[str]:
    data = b"".join(os.fsencode(path) + b"\0" for path in sorted(paths))
    rows = git("check-ignore", "--no-index", "-z", "--stdin", data=data, codes=(0, 1))
    return {os.fsdecode(p) for p in rows.split(b"\0") if p}


def verify() -> int:
    tracked = {os.fsdecode(p) for p in git("ls-files", "-z").split(b"\0") if p}
    errors = [f"Missing file: {p}" for p in sorted(REQUIRED - tracked)]
    errors.extend(f"Tracked exclusion: {p}" for p in sorted(ignored(tracked)))
    errors.extend(f"Missing ignore rule: {p}" for p in sorted(set(EXCLUDED) - ignored(set(EXCLUDED))))
    links = 0
    for path in sorted(REQUIRED & tracked):
        content = git("show", ":" + path).decode("utf-8")
        if not content.strip():
            errors.append(f"Empty file: {path}")
        if path == "LICENSE" and not content.startswith("MIT License"):
            errors.append("Unexpected project license")
        if not path.endswith(".md"):
            continue
        for target in re.findall(r"\]\(([^)]+)\)", content):
            url = urlsplit(target)
            if url.scheme or not url.path:
                continue
            resolved = (ROOT / path).parent.joinpath(unquote(url.path)).resolve()
            links += 1
            if not resolved.is_relative_to(ROOT) or resolved.relative_to(ROOT).as_posix() not in tracked:
                errors.append(f"Broken local link in {path}: {target}")
    if errors:
        print("\n".join(errors), file=sys.stderr)
        return 1
    print(f"PASS: {len(REQUIRED)} baseline files, {links} local links, "
          f"{len(EXCLUDED)} exclusion cases, MIT heading, no tracked exclusions.")
    return 0


if __name__ == "__main__":
    try:
        sys.exit(verify())
    except (OSError, RuntimeError, UnicodeError) as exc:
        sys.exit(f"Repository check failed: {exc}")
