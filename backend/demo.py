"""Interactive, review-first demo over the actual command line, never a renderer."""

from datetime import datetime
from pathlib import Path
import subprocess
import sys
import json


def run(module, *args):
    subprocess.run([sys.executable, "-m", module, *args], check=True)


def main():
    clip = Path(
        input("Existing MP4 path (use your own silent clip, at least 8 seconds): ")
        .strip()
        .strip('"')
    )
    if not clip.is_file():
        sys.exit("Input file not found.")
    folder = Path("private") / datetime.now().strftime("demo-%Y%m%d-%H%M%S")
    folder.mkdir(parents=True)
    plan = folder / "plan.json"
    idea = input("Short English video idea: ").strip()
    if not idea:
        sys.exit("A brief is required.")
    print("Planning two shots locally. This can take several minutes.")
    run(
        "backend.local",
        "cli",
        "plan",
        "--seconds",
        "16",
        "--count",
        "2",
        "--out",
        str(plan),
        "--",
        idea,
    )
    data = json.loads(plan.read_text(encoding="utf8"))
    for s in data["scenes"]:
        print(
            f"\nScene {s['scene_id']} ({s['duration_ms']} ms, requested {s['operation']})"
        )
        print(s["visual_prompt"])
        print(s["narration"])
    print("This will use the supplied footage twice with new narration and captions.")
    print("It does not run a generative video engine. The original audio is replaced.")
    if input("Approve this plan and assemble? [y/N] ").strip().lower() != "y":
        print(f"Stopped before assembly. Edit and review {plan} with the CLI.")
        return
    run("backend.cli", "approve", str(plan))
    dest = folder / "assembled.mp4"
    run(
        "backend.cli",
        "assemble",
        str(plan),
        str(clip),
        str(clip),
        "--voice",
        "kokoro",
        "--out",
        str(dest),
    )
    print("Verified output:", dest.resolve())


if __name__ == "__main__":
    try:
        main()
    except subprocess.CalledProcessError as e:
        sys.exit(e.returncode)
