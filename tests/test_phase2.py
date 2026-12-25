"""Contract and integration checks. No network service or renderer is imitated."""

import contextlib
import io
import importlib.util
import os
from ipaddress import IPv4Address
from pathlib import Path
import tempfile
import time
import unittest
import wave

from fastapi.testclient import TestClient
from pydantic import ValidationError

from backend.contracts import JobRequest, Plan, Problem, Project, Scene
from backend.api import create_app
from backend.director import Draft, Shot
from backend.serve import certificate
from pipeline import media
from pipeline.jobs import Jobs
from pipeline.store import Store, digest
from skills.registry import SKILLS

CLIP = os.getenv("VIDEOAI_TEST_CLIP")
LIVE = os.getenv("VIDEOAI_LIVE") == "1"


def wait_for(get):
    end = time.monotonic() + 300
    while time.monotonic() < end:
        info = get()
        if info["status"] not in ("queued", "running", "assembling"):
            return info
        time.sleep(0.2)
    raise TimeoutError("Worker did not finish")


def example(pid):
    shots = [
        Shot(
            script=text,
            narration=text,
            visual_prompt="Track the packet",
            operation=op,
            audio_cue="quiet",
        )
        for text, op in [("Send the request.", "motion"), ("Receive the reply.", "T2V")]
    ]
    return SKILLS["storyboard_skill"](
        pid,
        Project(idea="Packets", duration_ms=6001),
        Draft(title="Network traffic", scenes=shots),
        {},
        1,
    )


class CoreTests(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.home = Path(tmp.name)
        self.store = Store(self.home)
        self.pid = self.store.create("local", Project(idea="Packets", duration_ms=6001))
        self.plan = example(self.pid)

    def test_skills_and_timing(self):
        self.assertEqual(len(SKILLS), 7)
        self.assertEqual([s.duration_ms for s in self.plan.scenes], [3001, 3000])
        routes = SKILLS["track_router_skill"](self.plan, {})
        self.assertEqual(
            [r["payload"]["engine"] for r in routes], ["timeline", "diffusers"]
        )
        self.assertEqual(routes[1]["payload"]["conditioning"], "text")

    def test_dag_and_mismatch(self):
        for bad in (
            {"depends_on": [2]},
            {"duration_ms": 4000},
            {"scene_id": 2},
            {"track": "B"},
            {"operation": "shell"},
            {"command": "unexpected"},
        ):
            data = self.plan.model_dump()
            data["scenes"][0].update(bad)
            with self.assertRaises(ValidationError):
                Plan.model_validate(data)

    def test_media_contracts(self):
        for op, condition in [("I2V", "first_frame"), ("V2V", "source_video")]:
            scene = Scene(
                scene_id=1,
                duration_ms=4000,
                script="Review",
                narration="",
                visual_prompt="Track the subject",
                track="B",
                operation=op,
                asset_ids=["0" * 32],
            )
            self.assertEqual(
                SKILLS["ai_video_gen_skill"](scene)["conditioning"], condition
            )
            self.plan.scenes[0] = scene
            with self.assertRaises(Problem):
                SKILLS["track_router_skill"](self.plan, {})

    def test_owner_boundary_and_file_validation(self):
        with self.assertRaises(Problem):
            self.store.project("stranger", self.pid)
        for raw in (b"", b"not a valid MP4"):
            with self.assertRaises(Problem):
                self.store.ingest("local", self.pid, io.BytesIO(raw))
        self.assertEqual(self.store.assets(self.pid), {})

    def test_reject_unknown_revision_and_no_plan(self):
        with self.assertRaises(Problem):
            self.store.approve("local", self.pid, 1)
        with self.assertRaises(Problem):
            Jobs(self.store).submit(
                "local",
                JobRequest(project_id=self.pid, revision=1, request_key="early"),
            )

    def test_single_worker(self):
        with Jobs(self.store):
            with self.assertRaises(Problem):
                with Jobs(self.store):
                    self.fail("Second worker took ownership")

    def test_tls_identity(self):
        with contextlib.redirect_stdout(io.StringIO()):
            a = certificate(self.home, IPv4Address("192.168.1.4"))
            first = Path(a["ssl_certfile"]).read_bytes()
            b = certificate(self.home, IPv4Address("192.168.1.4"))
        self.assertEqual(first, Path(b["ssl_certfile"]).read_bytes())

    def test_pairing_and_revocation(self):
        app = create_app(self.home)
        with TestClient(app) as c:
            self.assertEqual(c.get("/v1/projects").status_code, 401)
            code = app.state.access.issue()
            device = c.post("/v1/pair", json={"code": code}).json()
            self.assertEqual(c.post("/v1/pair", json={"code": code}).status_code, 403)
            user = {"Authorization": "Bearer " + device["access_token"]}
            admin = {"Authorization": "Bearer " + app.state.access.local}
            self.assertEqual(c.get("/v1/projects", headers=user).json(), [])
            self.assertEqual(
                c.get(f"/v1/projects/{self.pid}/assets", headers=user).status_code, 404
            )
            url = "/v1/devices/" + device["device_id"]
            self.assertEqual(c.delete(url, headers=user).status_code, 403)
            self.assertTrue(c.delete(url, headers=admin).json()["revoked"])
            self.assertEqual(c.get("/v1/projects", headers=user).status_code, 401)

    def test_tts_overflow_and_language(self):
        with self.assertRaises(Problem):
            media.narrate("مرحبا", self.home / "voice.wav", "flite")
        with self.assertRaises(Problem):
            media.normalize(self.home, self.home, self.home, "16:9", 500, 1000)

    @unittest.skipUnless(media.supports("flite"), "FFmpeg flite unavailable")
    def test_real_flite(self):
        p = self.home / "speak.wav"
        self.assertGreater(media.narrate("The file arrived.", p, "flite"), 150)
        with wave.open(str(p)) as w:
            self.assertTrue(any(w.readframes(w.getnframes())))

    @unittest.skipUnless(
        importlib.util.find_spec("kokoro_onnx")
        and all((media.MODELS / x).is_file() for x in media.KOKORO),
        "Install optional voice engine and weights",
    )
    def test_kokoro(self):
        p = self.home / "speak.wav"
        self.assertGreater(
            media.narrate("Listen to this short network report.", p, "kokoro"), 300
        )
        with wave.open(str(p)) as f:
            self.assertEqual(f.getframerate(), 24000)
            self.assertTrue(any(f.readframes(f.getnframes())))

    def test_pairing_expiry(self):
        auth = create_app(self.home).state.access
        code = auth.issue()
        auth.pending = (code, time.monotonic() - 1)
        with self.assertRaises(Problem):
            auth.consume(code)

    def test_asset_limit(self):
        app = create_app(self.home)
        with TestClient(
            app, headers={"Authorization": "Bearer " + app.state.access.local}
        ) as c:
            r = c.post(
                "/v1/assets",
                params={"project_id": self.pid},
                content=b"x",
                headers={"Content-Length": str(media.MAX_BYTES + 1)},
            )
            self.assertEqual(r.status_code, 413)

    @unittest.skipUnless(CLIP, "Set VIDEOAI_TEST_CLIP to your own MP4")
    def test_real_assembly(self):
        with Path(CLIP).open("rb") as src:
            aid = self.store.ingest("local", self.pid, src)
        self.assertEqual(self.store.assets(self.pid)[aid]["kind"], "video")
        with Path(CLIP).open("rb") as src:
            self.assertEqual(self.store.ingest("local", self.pid, src), aid)
        voice = self.home / "wave.wav"
        ms = media.narrate(
            "An example.", voice, "flite" if media.supports("flite") else "off"
        )
        part = self.home / "test.mkv"
        media.normalize(Path(CLIP).resolve(), voice, part, "16:9", 3000, ms)
        dest = self.home / "final.mp4"
        report = media.assemble(
            [part, part],
            [(0, 3000, "First"), (3000, 6000, "Second")],
            dest,
            "16:9",
            6000,
            "soft",
            voice,
        )
        self.assertLessEqual(abs(report["duration_ms"] - 6000), 100)
        self.assertIn("00:00:03,000", (self.home / "captions.srt").read_text())

    @unittest.skipUnless(
        LIVE and CLIP, "Set VIDEOAI_LIVE=1 and VIDEOAI_TEST_CLIP, start llama-server"
    )
    def test_live_director_to_export(self):
        app = create_app(self.home)
        headers = {"Authorization": "Bearer " + app.state.access.local}
        with TestClient(app, headers=headers) as c:
            pid = c.post(
                "/v1/projects",
                json={
                    "idea": "A phone requests a file.",
                    "count": 2,
                    "duration_ms": 12000,
                    "mode": "generative",
                },
            ).json()["project_id"]
            url = f"/v1/plans/{pid}"
            response = c.post(f"/v1/projects/{pid}/plans")
            self.assertEqual(response.status_code, 201, response.text)
            p = response.json()
            self.assertEqual([x["track"] for x in p["scenes"]], ["B", "B"])
            raw = Path(CLIP).read_bytes()
            a = c.post("/v1/assets", params={"project_id": pid}, content=raw).json()[
                "asset_id"
            ]
            p["scenes"][0].update(operation="V2V", asset_ids=[a], narration="One.")
            p["scenes"][1].update(narration="Two.")
            revised = c.put(url, json=p).json()
            self.assertEqual(revised["revision"], 2)
            self.assertEqual(c.put(url, json=p).status_code, 409)
            self.assertEqual(
                c.post(url + "/approve", json={"revision": 1}).status_code, 409
            )
            self.assertEqual(
                c.post(url + "/approve", json={"revision": 2}).status_code, 200
            )
            req = {
                "revision": 2,
                "project_id": pid,
                "request_key": "routed",
                "voice": "off",
            }
            if "B" not in c.get("/v1/capabilities").json()["render_engines"]:
                jid = c.post("/v1/jobs", json=req).json()["job_id"]
                self.assertEqual(
                    wait_for(lambda: c.get("/v1/jobs/" + jid).json())["status"],
                    "blocked",
                )
            req.update(request_key="stage", clips=[a, a])
            jid = c.post("/v1/jobs", json=req).json()["job_id"]
            self.assertEqual(c.post("/v1/jobs", json=req).json()["job_id"], jid)
            self.assertEqual(
                c.post("/v1/jobs", json={**req, "captions": "off"}).status_code, 409
            )
            job = wait_for(lambda: c.get("/v1/jobs/" + jid).json())
            self.assertEqual(job["status"], "ready", job)
            self.assertEqual(
                job["result"]["sha256"],
                digest(self.home / "output" / jid / "video.mp4"),
            )
            self.assertEqual(
                c.get(
                    "/v1/artifacts/" + jid, headers={"Range": "bytes=0-127"}
                ).status_code,
                206,
            )
            new = c.post(f"/v1/jobs/{jid}/scenes/1/retry").json()["job_id"]
            retried = wait_for(lambda: c.get("/v1/jobs/" + new).json())
            self.assertEqual(
                [s["cached"] for s in retried["result"]["scenes"]], [False, True]
            )
        # A real queued request persists until a worker is opened. Cancellation is durable too.
        queue = Jobs(self.store)
        saved = JobRequest.model_validate({**req, "request_key": "recover"})
        pending = queue.submit("local", saved)
        cancelled = queue.submit(
            "local", saved.model_copy(update={"request_key": "cancel"})
        )
        queue.cancel("local", cancelled)
        with Jobs(self.store) as restarted:
            self.assertEqual(
                wait_for(lambda: restarted.get("local", pending))["status"], "ready"
            )
            self.assertEqual(restarted.get("local", cancelled)["status"], "cancelled")


if __name__ == "__main__":
    unittest.main()
