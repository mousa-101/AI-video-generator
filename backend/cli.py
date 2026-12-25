"""Local command-line harness. Share the same persistence and worker as the API."""

import argparse
import json
import os
import shutil
import sys
import time
from pathlib import Path

from pydantic import ValidationError

from backend import director
from backend.contracts import JobRequest, Plan, Problem, Project
from pipeline.jobs import Jobs
from pipeline.media import KOKORO, MODELS, supports
from pipeline.store import Store, identifier
from skills.registry import SKILLS


def capabilities(home=None):
    from engines.hardware import probe

    info = probe(home)
    return {
        "llm": director.available(),
        "ffmpeg": bool(shutil.which("ffmpeg")),
        "ffprobe": bool(shutil.which("ffprobe")),
        "flite": supports("flite"),
        "kokoro_files": all((MODELS / name).exists() for name in KOKORO),
        "skills": list(SKILLS),
        "existing_clip_assembly": True,
        "render_engines": (["A"] if info["timeline"] else [])
        + (["B"] if info["profile"] else []),
        "hardware": info,
    }


def output(data):
    print(json.dumps(data, ensure_ascii=False, indent=2), flush=True)


def main():
    parser = argparse.ArgumentParser(description="Video.ai local planning and assembly")
    parser.add_argument("--home", default=os.environ.get("VIDEOAI_HOME", "state"))
    commands = parser.add_subparsers(dest="command", required=True)
    commands.add_parser("doctor")
    create = commands.add_parser("plan")
    create.add_argument("idea")
    create.add_argument("--seconds", type=int, default=12)
    create.add_argument("--count", type=int, default=2)
    create.add_argument("--mode", default="auto")
    create.add_argument("--language", default="en")
    create.add_argument("--aspect", default="16:9")
    create.add_argument("--reference", type=Path, action="append", default=[])
    create.add_argument("--out", type=Path, required=True)
    edit = commands.add_parser("edit")
    edit.add_argument("file", type=Path)
    approve = commands.add_parser("approve")
    approve.add_argument("file", type=Path)
    for name in ("assemble", "render"):
        job = commands.add_parser(name)
        job.add_argument("file", type=Path)
        if name == "assemble":
            job.add_argument("clips", type=Path, nargs="+")
        else:
            job.add_argument(
                "--allow-fallback",
                action="store_true",
                help="Allow auto mode to replace unavailable Wan shots with titles",
            )
        job.add_argument("--out", type=Path, required=True)
        job.add_argument(
            "--voice", choices=("kokoro", "flite", "off"), default="kokoro"
        )
        job.add_argument("--captions", choices=("soft", "burn", "off"), default="soft")
        job.add_argument("--wav", type=Path)
        job.add_argument("--retry-scene", type=int)
        job.add_argument("--key", default=identifier())
    args = parser.parse_args()
    if args.command == "doctor":
        output(capabilities(args.home))
        return
    store = Store(args.home)
    owner = "local"

    def add(file):
        with file.open("rb") as stream:
            return store.ingest(owner, pid, stream, file.stem)

    if args.command == "plan":
        if args.out.exists():
            raise Problem("Use an unused plan filename")
        spec = Project(
            idea=args.idea,
            count=args.count,
            language=args.language,
            duration_ms=args.seconds * 1000,
            aspect_ratio=args.aspect,
            mode=args.mode,
        )
        pid = store.create(owner, spec)
        for ref in args.reference:
            add(ref)
        plan = store.save(owner, pid)
        args.out.write_text(plan.model_dump_json(indent=2), encoding="utf-8")
        output(
            {"review": str(args.out), "project_id": pid, "assets": store.assets(pid)}
        )
        return
    plan = Plan.model_validate_json(args.file.read_text(encoding="utf-8-sig"))
    pid = plan.project_id
    if args.command == "edit":
        updated = store.save(owner, pid, plan)
        args.file.write_text(updated.model_dump_json(indent=2), encoding="utf-8")
        output({"review": str(args.file), "revision": updated.revision})
        return
    current, approved = store.plan(owner, pid)
    if current != plan:
        raise Problem(
            "File changed or obsolete. Save valid changes with edit and review again."
        )
    if args.command == "approve":
        store.approve(owner, pid, plan.revision)
        output(
            {
                "approved": plan.revision,
                "commands": SKILLS["track_router_skill"](plan, store.assets(pid)),
            }
        )
        return
    if not approved:
        raise Problem("Approve the storyboard first")
    if args.out.exists() or args.out.suffix.lower() != ".mp4":
        raise Problem("Choose an unused .mp4 output path")
    request = JobRequest(
        project_id=pid,
        revision=plan.revision,
        request_key=args.key,
        clips=[add(f) for f in getattr(args, "clips", [])],
        allow_fallback=getattr(args, "allow_fallback", False),
        voice=args.voice,
        captions=args.captions,
        soundtrack=add(args.wav) if args.wav else None,
        regenerate=args.retry_scene,
    )
    with Jobs(store) as queue:
        jid = queue.submit(owner, request)
        seen = 0
        while True:
            state = queue.get(owner, jid)
            for e in state["events"][seen:]:
                print(e["message"], file=sys.stderr, flush=True)
            seen = len(state["events"])
            if state["status"] in ("ready", "failed", "blocked", "cancelled"):
                break
            time.sleep(0.25)
        if state["status"] != "ready":
            raise Problem(state["error"] or state["status"])
        args.out.parent.mkdir(parents=True, exist_ok=True)
        with (
            args.out.open("xb") as dest,
            (store.root / "output" / jid / "video.mp4").open("rb") as src,
        ):
            shutil.copyfileobj(src, dest)
        output(state)


if __name__ == "__main__":
    try:
        main()
    except (ValidationError, Problem, OSError, TimeoutError) as exc:
        sys.exit(str(exc))
