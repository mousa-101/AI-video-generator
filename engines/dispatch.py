"""Render one approved shot, recording what actually produced it."""

import json
import os
import subprocess
import sys
import time
from dataclasses import dataclass
from pathlib import Path

import psutil

from backend.contracts import Problem
from engines import hardware, motion, weights
from skills.registry import SKILLS


class Blocked(Problem):
    """No usable generative worker for the requested scene."""


@dataclass(frozen=True)
class Choice:
    track: str
    profile: str
    reason: str | None = None

    def stamp(self):
        return [
            self.track,
            self.profile,
            os.getenv("VIDEOAI_CPU_BF16") == "1"
            if self.profile.startswith("cpu")
            else None,
            weights.IDENTITY if self.track == "B" else None,
        ]


def alternative(reason, permit):
    if not permit:
        raise Blocked(reason, 503)
    return Choice("A", "timeline", reason)


def decide(plan, request, root):
    if request.clips:
        return Choice("supplied", "mp4")
    if not any(s.track == "B" for s in plan.scenes):
        return Choice("A", "timeline")
    info = hardware.probe(root)
    permit = plan.mode == "auto" and request.allow_fallback
    if info["reason"]:
        return alternative(info["reason"], permit)
    try:
        weights.verify()
    except (OSError, ValueError) as exc:
        raise Blocked(
            "Wan assets failed integrity checks. Run the offline verifier.", 503
        ) from exc
    return Choice("B", info["profile"])


def select(scene, choice):
    if scene.track == "A" and choice.track != "supplied":
        return Choice("A", "timeline")
    return choice


def run_worker(command, profile, reference, folder, progress, check):
    task = dict(command, profile=profile, source=str(reference) if reference else None)
    (folder / "request.json").write_text(json.dumps(task), encoding="utf-8")
    log = folder / "worker.log"
    metrics = folder / "metrics.json"
    metrics.unlink(missing_ok=True)
    (folder / "raw.mp4").unlink(missing_ok=True)
    deadline = time.monotonic() + (1200 if profile == "cpu-check" else 7200)
    peak = 0
    env = dict(
        os.environ,
        HF_HUB_OFFLINE="1",
        TRANSFORMERS_OFFLINE="1",
        HF_HUB_DISABLE_TELEMETRY="1",
    )
    with (
        log.open("wb") as sink,
        subprocess.Popen(
            [sys.executable, "-u", "-m", "engines.wan", str(folder)],
            stdout=sink,
            stderr=subprocess.STDOUT,
            stdin=subprocess.DEVNULL,
            env=env,
        ) as worker,
    ):
        try:
            observed = psutil.Process(worker.pid)
            with log.open(encoding="utf-8", errors="replace") as stream:
                while worker.poll() is None:
                    check()
                    if time.monotonic() >= deadline:
                        raise Blocked("Wan exceeded its render time budget")
                    try:
                        peak = max(peak, observed.memory_info().rss)
                    except psutil.NoSuchProcess:
                        break
                    for line in stream:
                        if line.startswith(
                            ("Encoding prompt", "Loading Wan", "Denoising ")
                        ):
                            progress(line.strip()[:60])
                    time.sleep(0.4)
        finally:
            if worker.poll() is None:
                worker.kill()
            code = worker.wait()
    if code in (75, -9):
        raise MemoryError
    if code or not metrics.is_file():
        if os.getenv("VIDEOAI_WAN_DEBUG") == "1":
            print(
                log.read_text(encoding="utf-8", errors="replace")[-2400:],
                file=sys.stderr,
            )
        raise Blocked(
            f"Wan worker failed (exit {code}). Check model versions, host drivers and media."
        )
    data = json.loads(metrics.read_text("utf-8"))
    data["peak_rss_mib"] = peak // 2**20
    return data


def render(choice, scene, command, reference, dest: Path, progress, check):
    if choice.track == "A":
        # A fallback is a title about the scene. It never impersonates a neural transformation.
        payload = (
            command["payload"]
            if scene.track == "A"
            else SKILLS["code_animation_skill"](
                scene.model_copy(
                    update={"track": "A", "operation": "motion", "asset_ids": []}
                )
            )
        )
        return motion.render(payload, scene.scene_id, command["aspect_ratio"], dest)
    try:
        return run_worker(
            command, choice.profile, reference, dest.parent, progress, check
        )
    except MemoryError as exc:
        if choice.profile == "cuda":
            progress("Memory pressure. Retrying with sequential CPU offload")
            try:
                data = run_worker(
                    command, "low", reference, dest.parent, progress, check
                )
                data["retry_reason"] = "Insufficient memory for CUDA profile"
                return data
            except MemoryError:
                pass
        raise Blocked(
            "Wan ran out of memory. Use a larger host or approve Track A."
        ) from exc
