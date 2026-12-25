"""Durable single-worker queue with exclusive ownership and safe restart."""

import hashlib
import json
import os
import tempfile
import threading
from pathlib import Path

from backend.contracts import JobRequest, Problem
from engines import dispatch
from pipeline import media
from pipeline.store import digest, identifier
from skills.registry import SKILLS


class Cancelled(Exception):
    """Execution stopped between bounded, atomic steps."""


class Jobs:
    def __init__(self, store):
        self.store = store
        self.wake = threading.Event()
        self.stop = threading.Event()
        self.thread = None

    def __enter__(self):
        # A process lock expires even if the worker crashes.
        self.lock = (self.store.root / "worker.lock").open("a+b")
        self.lock.seek(0)
        try:
            if os.name == "nt":
                import msvcrt

                msvcrt.locking(self.lock.fileno(), msvcrt.LK_NBLCK, 1)
            else:
                import fcntl

                fcntl.flock(self.lock, fcntl.LOCK_EX | fcntl.LOCK_NB)
        except OSError as exc:
            self.lock.close()
            raise Problem("A worker already owns this data folder", 409) from exc
        with self.store.db(True) as c:
            c.execute(
                "UPDATE jobs SET state='queued',done=0 WHERE state IN ('running','assembling')"
            )
        self.thread = threading.Thread(target=self.worker, daemon=True)
        self.thread.start()
        return self

    def __exit__(self, *args):
        self.stop.set()
        self.wake.set()
        self.thread.join()
        self.lock.close()

    def submit(self, owner, request: JobRequest):
        pid = request.project_id
        self.store.project(owner, pid)
        data = request.model_dump_json()
        with self.store.db(True) as c:
            exists = c.execute(
                "SELECT id,data FROM jobs WHERE project=? AND key=?",
                (pid, request.request_key),
            ).fetchone()
            if exists:
                if JobRequest.model_validate_json(exists["data"]) != request:
                    raise Problem(
                        "Request key already used with different options", 409
                    )
                return exists["id"]
            row = c.execute(
                """SELECT plans.data FROM plans JOIN projects ON projects.id=plans.project
                         WHERE plans.project=? AND revision=current_rev AND revision=? AND approved=1""",
                (pid, request.revision),
            ).fetchone()
            if not row:
                raise Problem("Approve the latest revision before submitting", 409)
            scenes = json.loads(row[0])["scenes"]
            if request.clips and len(request.clips) != len(scenes):
                raise Problem("Supply exactly one existing clip per scene")
            if request.regenerate and request.regenerate not in [
                s["scene_id"] for s in scenes
            ]:
                raise Problem("Unknown scene")
            assets = self.store.assets(pid)
            if any(assets.get(a, {}).get("kind") != "video" for a in request.clips):
                raise Problem(
                    "A supplied clip is missing or belongs to a different project"
                )
            if (
                request.soundtrack
                and assets.get(request.soundtrack, {}).get("kind") != "audio"
            ):
                raise Problem("Expected a WAV from the same project")
            jid = identifier()
            c.execute(
                "INSERT INTO jobs(id,project,key,data,state) VALUES(?,?,?,?,'queued')",
                (jid, pid, request.request_key, data),
            )
        self.wake.set()
        return jid

    def get(self, owner, jid):
        with self.store.db() as c:
            row = c.execute(
                """SELECT j.* FROM jobs j JOIN projects p ON j.project=p.id
                           WHERE j.id=? AND p.owner=?""",
                (jid, owner),
            ).fetchone()
            if not row:
                raise Problem("Job not found", 404)
            events = [
                dict(x)
                for x in c.execute(
                    "SELECT at,message FROM events WHERE job=? ORDER BY seq", (jid,)
                )
            ]
        return {
            "job_id": jid,
            "status": row["state"],
            "completed": row["done"],
            "request": json.loads(row["data"]),
            "events": events,
            "error": row["error"],
            "result": json.loads(row["result"]) if row["result"] else None,
        }

    def cancel(self, owner, jid):
        self.get(owner, jid)
        with self.store.db(True) as c:
            c.execute(
                "UPDATE jobs SET state='cancelled' WHERE id=? AND state IN ('running','queued','assembling')",
                (jid,),
            )
        return self.get(owner, jid)

    def mark(self, jid, state, message, done=None, result=None, error=None):
        with self.store.db(True) as c:
            changed = c.execute(
                """UPDATE jobs SET state=?,done=coalesce(?,done),result=?,error=?
                            WHERE id=? AND state!='cancelled'""",
                (state, done, json.dumps(result) if result else None, error, jid),
            )
            if not changed.rowcount:
                raise Cancelled
            c.execute("INSERT INTO events(job,message) VALUES(?,?)", (jid, message))

    def worker(self):
        while not self.stop.is_set():
            with self.store.db(True) as c:
                row = c.execute("""SELECT j.id,j.data,p.owner FROM jobs j JOIN projects p ON j.project=p.id
                    WHERE j.state='queued' ORDER BY j.rowid LIMIT 1""").fetchone()
                if row:
                    c.execute(
                        "UPDATE jobs SET state='running' WHERE id=?", (row["id"],)
                    )
            if not row:
                self.wake.wait(1)
                self.wake.clear()
                continue
            jid = row["id"]
            try:
                try:
                    for attempt in range(3):
                        try:
                            self.process(
                                jid,
                                row["owner"],
                                JobRequest.model_validate_json(row["data"]),
                            )
                            break
                        except TimeoutError:
                            if attempt == 2:
                                raise Problem("Timed out after three attempts")
                            self.mark(jid, "running", f"Timeout. Retry {attempt + 1}")
                            self.stop.wait(2**attempt)
                except dispatch.Blocked as exc:
                    self.mark(
                        jid,
                        "blocked",
                        str(exc),
                        result={"video": False},
                        error=str(exc),
                    )
                except Problem as exc:
                    self.mark(jid, "failed", "Stopped", error=str(exc))
                except Exception as exc:
                    if isinstance(exc, Cancelled):
                        raise
                    self.mark(jid, "failed", "Worker error", error=type(exc).__name__)
            except Cancelled:
                continue

    def process(self, jid, owner, req):
        pid = req.project_id
        plan, _ = self.store.plan(owner, pid, req.revision)
        assets = self.store.assets(pid)
        payloads = SKILLS["track_router_skill"](plan, assets)
        root = self.store.root
        self.mark(jid, "running", "Checking engines and assets", done=0)
        choice = dispatch.decide(plan, req, root)
        parts, captions, evidence = [], [], []
        keys = {}
        changed = set()
        offset = 0

        def check():
            if self.stop.is_set():
                # Leave the running row recoverable on startup.
                raise Cancelled
            with self.store.db() as c:
                if (
                    c.execute("SELECT state FROM jobs WHERE id=?", (jid,)).fetchone()[0]
                    == "cancelled"
                ):
                    raise Cancelled

        def progress(message):
            self.mark(jid, "running", message)

        with tempfile.TemporaryDirectory(dir=root / "work") as tmp:
            folder = Path(tmp)
            for n, (scene, command) in enumerate(
                zip(plan.scenes, payloads, strict=True)
            ):
                sid = scene.scene_id
                self.mark(jid, "running", f"Preparing scene {sid}", done=n)
                selected = dispatch.select(scene, choice)
                aid = req.clips[n] if req.clips else next(iter(scene.asset_ids), None)
                reference = root / "assets" / aid if aid else None
                if reference and digest(reference) != assets[aid]["sha256"]:
                    raise Problem("Input integrity check failed")
                force = sid == req.regenerate or bool(
                    changed.intersection(scene.depends_on)
                )
                while True:
                    if selected.reason:
                        progress(f"Scene {sid} using A instead of B: {selected.reason}")
                    keydata = [
                        "phase3.0",
                        pid,
                        scene.model_dump(),
                        plan.aspect_ratio,
                        req.voice,
                        selected.stamp(),
                        assets[aid]["sha256"] if aid else None,
                        [keys[i] for i in scene.depends_on],
                    ]
                    key = hashlib.sha256(
                        json.dumps(keydata, sort_keys=True).encode()
                    ).hexdigest()
                    part = root / "cache" / (key + ".mkv")
                    info = part.with_suffix(".json")
                    cached = False
                    if not force and part.exists() and info.exists():
                        try:
                            meta = json.loads(info.read_text(encoding="utf-8"))
                            cached = meta["sha256"] == digest(part)
                        except (KeyError, ValueError, TypeError):
                            cached = False
                    if cached:
                        break
                    if selected.track == "supplied":
                        source, metrics = reference, {}
                        break
                    progress(
                        f"Rendering {sid} on {selected.track} ({selected.profile})"
                    )
                    source = folder / "raw.mp4"
                    try:
                        metrics = dispatch.render(
                            selected, scene, command, reference, source, progress, check
                        )
                    except dispatch.Blocked as exc:
                        selected = dispatch.alternative(
                            str(exc), req.allow_fallback and plan.mode == "auto"
                        )
                        choice = selected
                        continue
                    check()
                    break
                keys[sid] = key
                if not cached:
                    changed.add(sid)
                    voicefile = folder / "voice.wav"
                    ms = SKILLS["tts_narration_skill"](
                        scene.narration, voicefile, req.voice
                    )
                    self.mark(jid, "running", f"Normalizing scene {sid}")
                    media.normalize(
                        source,
                        voicefile,
                        folder / "stage.mkv",
                        plan.aspect_ratio,
                        scene.duration_ms,
                        ms,
                    )
                    meta = {
                        "metrics": metrics,
                        "speech_ms": ms,
                        "sha256": digest(folder / "stage.mkv"),
                    }
                    (folder / "meta.json").write_text(json.dumps(meta))
                    os.replace(folder / "stage.mkv", part)
                    os.replace(folder / "meta.json", info)
                parts.append(part)
                captions.append(
                    (
                        offset,
                        offset + (meta["speech_ms"] or scene.duration_ms),
                        scene.narration or scene.script,
                    )
                )
                offset += scene.duration_ms
                evidence.append(
                    {
                        "scene_id": sid,
                        "source": "supplied" if req.clips else "rendered",
                        "actual_track": selected.track,
                        "fallback_reason": selected.reason,
                        "requested_track": scene.track,
                        "cached": cached,
                        **meta,
                    }
                )
                self.mark(jid, "running", f"Scene {sid} finished", done=n + 1)
            self.mark(jid, "assembling", "Combining scenes and audio")
            dest = folder / "video.mp4"
            music = root / "assets" / req.soundtrack if req.soundtrack else None
            if music and digest(music) != assets[req.soundtrack]["sha256"]:
                raise Problem("Audio integrity check failed")
            report = SKILLS["ffmpeg_assembler_skill"](
                parts,
                captions,
                dest,
                plan.aspect_ratio,
                plan.duration_ms,
                req.captions,
                music,
            )
            output = root / "output" / jid
            output.mkdir(exist_ok=True)
            self.mark(jid, "assembling", "Media checks passed")
            if req.captions != "off":
                os.replace(folder / "captions.srt", output / "captions.srt")
            os.replace(dest, output / "video.mp4")
            self.mark(
                jid,
                "ready",
                "MP4 verified",
                result={
                    "video": True,
                    "sha256": digest(output / "video.mp4"),
                    "report": report,
                    "scenes": evidence,
                    "commands": payloads,
                },
            )
