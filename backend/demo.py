"""Review a real local plan before choosing to render or assemble it."""

import json
import subprocess
import sys
from datetime import datetime
from pathlib import Path


def run(module, *args):
    subprocess.run([sys.executable, "-m", module, *args], check=True)


def main():
    generate = "--render" in sys.argv
    if not generate:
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
        "--mode",
        "programmatic" if generate else "auto",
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
        print(s["script"])
        print(s["visual_prompt"])
        print(s["narration"])
    if generate:
        print(
            "Track A will render the two headings on CPU with captions and local narration."
        )
    else:
        print(
            "This will use the supplied footage twice with new narration and captions."
        )
        print(
            "It does not run a generative video engine. The original audio is replaced."
        )
    if input("Approve this plan and export? [y/N] ").strip().lower() != "y":
        print(f"Stopped before assembly. Edit and review {plan} with the CLI.")
        return
    run("backend.cli", "approve", str(plan))
    dest = folder / ("motion.mp4" if generate else "assembled.mp4")
    run(
        "backend.cli",
        "render" if generate else "assemble",
        str(plan),
        *([] if generate else [str(clip), str(clip)]),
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
