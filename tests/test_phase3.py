"""Exercise real renderers, real queues and opt-in, full-weight CPU inference."""

import json
import os
import tempfile
import time
import unittest
from pathlib import Path

from pydantic import ValidationError

from backend.contracts import JobRequest, Plan, Problem, Project, Scene
from engines import hardware, motion, wan, weights
from pipeline import media
from pipeline.jobs import Jobs
from pipeline.store import Store
from skills.registry import motion as describe

IMAGE = os.getenv("VIDEOAI_TEST_IMAGE")
CLIP = os.getenv("VIDEOAI_TEST_CLIP")
LIVE = os.getenv("VIDEOAI_TEST_WAN") == "1"


def shot(sid, op="motion", aid=None, **extra):
    return Scene(
        scene_id=sid,
        duration_ms=2000,
        script="Packet delivery",
        visual_prompt="A blue paper kite sways above green hills under white clouds.",
        narration="",
        track="A" if op == "motion" else "B",
        operation=op,
        seed=71,
        asset_ids=[aid] if aid else [],
        **extra,
    )


class Engines(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.home = Path(tmp.name)
        self.store = Store(self.home)
        self.pid = self.store.create("local", Project(idea="Video engine test"))

    def approve(self, scenes, mode="auto"):
        # Seed an actual first revision from a hand-authored storyboard. Approval uses the public store.
        plan = Plan(
            project_id=self.pid,
            revision=1,
            title="The journey",
            language="en",
            duration_ms=sum(s.duration_ms for s in scenes),
            mode=mode,
            aspect_ratio="1:1",
            scenes=scenes,
        )
        with self.store.db(True) as db:
            db.execute(
                "INSERT INTO plans(project,revision,data) VALUES(?,1,?)",
                (self.pid, plan.model_dump_json()),
            )
            db.execute("UPDATE projects SET current_rev=1 WHERE id=?", (self.pid,))
        self.store.approve("local", self.pid, 1)

    def render(self, key, **options):
        req = JobRequest(
            project_id=self.pid, request_key=key, revision=1, voice="off", **options
        )
        with Jobs(self.store) as queue:
            jid = queue.submit("local", req)
            end = time.monotonic() + (7200 if LIVE else 120)
            while time.monotonic() < end:
                state = queue.get("local", jid)
                if state["status"] in ("ready", "failed", "blocked", "cancelled"):
                    return state
                time.sleep(0.2)
            queue.cancel("local", jid)
            self.fail("Job timed out")

    def asset(self, path):
        with Path(path).open("rb") as stream:
            return self.store.ingest("local", self.pid, stream)

    def test_memory_policy(self):
        for vram, expected in [
            (0, None),
            (4095, None),
            (4096, "low"),
            (12287, "low"),
            (12288, "cuda"),
        ]:
            self.assertEqual(hardware.select("auto", 9000, 4096, vram)[0], expected)
        self.assertIsNone(hardware.select("auto", 3000, 4096, 16384)[0])
        self.assertIsNone(hardware.select("cpu-check", 10000, 80, 0)[0])
        self.assertEqual(hardware.select("cpu", 9000, 4096, 0)[0], "cpu")
        for profile in ["cpu-check", "cpu", "low", "cuda"]:
            w, h, n, _ = wan.settings(profile, "9:16", 3000)
            self.assertLess(w, h)
            self.assertEqual((w % 16, h % 16, n % 4), (0, 0, 1))

    def test_weights_reject_corruption(self):
        p = self.home / "model_index.json"
        p.write_bytes(b"0" * weights.FILES[p.name]["size"])
        with self.assertRaises(ValueError):
            weights.check(self.home, p.name)

    def test_restricted_layout(self):
        for bad in [
            {"presentation": "chart"},
            {"steps": ["A"]},
            {"presentation": "chart", "bars": [{"label": "A", "value": -1}]},
        ]:
            with self.assertRaises(ValidationError):
                shot(1, **bad)
        self.assertNotIn("\\", motion.literal(r"Text {\pos(0,0)}"))
        with self.assertRaises(Problem):
            motion.fit("W" * 800, 300, 150, 34)

    @unittest.skipUnless(media.supports("ass"), "FFmpeg libass required")
    def test_layouts_are_animated(self):
        for ratio, scene in [
            ("1:1", shot(1, camera="zoom")),
            ("9:16", shot(2, presentation="slide", camera="pan")),
            (
                "16:9",
                shot(
                    3,
                    presentation="chart",
                    bars=[
                        {"label": "LAN", "value": 52.75},
                        {"label": "WAN", "value": 18},
                    ],
                ),
            ),
            ("1:1", shot(4, presentation="steps", steps=["Send", "Route", "Deliver"])),
        ]:
            if scene.scene_id == 2:
                scene.script = "كيف تصل البيانات؟"
            dest = self.home / "render.mp4"
            motion.render(describe(scene), scene.scene_id, ratio, dest)
            report = media.inspect(dest)
            self.assertEqual(report["duration_ms"], 2000)
            self.assertEqual(
                (report["streams"][0]["width"], report["streams"][0]["height"]),
                motion.SIZES[ratio],
            )
            decoded = media.command(
                ["ffmpeg", "-v", "error", "-i", str(dest), "-f", "framemd5", "-"]
            ).decode()
            sums = {
                r.split(",")[-1] for r in decoded.splitlines() if not r.startswith("#")
            }
            self.assertGreater(len(sums), 8)
            self.assertFalse(
                any(p.suffix in (".jpg", ".png") for p in self.home.iterdir())
            )

    @unittest.skipUnless(media.supports("ass"), "FFmpeg libass required")
    def test_retry_dependents_and_integrity(self):
        self.approve([shot(1), shot(2, depends_on=[1]), shot(3)], "programmatic")
        job = self.render("start", captions="burn")
        self.assertEqual(job["status"], "ready", job)
        self.assertEqual(job["result"]["report"]["duration_ms"], 6000)
        retry = self.render("retry", regenerate=1)
        rows = retry["result"]["scenes"]
        self.assertEqual([s["cached"] for s in rows], [False, False, True])
        for part in (self.home / "cache").glob("*.mkv"):
            part.write_bytes(b"corrupt")
        refreshed = self.render("repair")
        self.assertEqual(
            [s["cached"] for s in refreshed["result"]["scenes"]], [False] * 3
        )

    def test_forced_generative_never_substitutes(self):
        old = os.environ.get("VIDEOAI_WAN_MODE")
        os.environ["VIDEOAI_WAN_MODE"] = "off"
        try:
            self.approve([shot(1, "T2V"), shot(2, "T2V")], "generative")
            job = self.render("forced", allow_fallback=True)
            self.assertEqual(job["status"], "blocked")
            self.assertFalse(job["result"]["video"])
            self.assertEqual(list((self.home / "output").iterdir()), [])
        finally:
            if old is None:
                del os.environ["VIDEOAI_WAN_MODE"]
            else:
                os.environ["VIDEOAI_WAN_MODE"] = old

    def test_same_timeline_is_repeatable(self):
        scene = shot(
            1,
            presentation="chart",
            bars=[{"label": "Zero", "value": 0}, {"label": "Peak", "value": 100}],
        )
        outputs = []
        for n in range(2):
            path = self.home / f"render-{n}.mp4"
            motion.render(describe(scene), scene.scene_id, "16:9", path)
            outputs.append(path.read_bytes())
        self.assertTrue(outputs[0])
        self.assertEqual(*outputs)

    def test_fallback_and_denial(self):
        old = os.environ.get("VIDEOAI_WAN_MODE")
        os.environ["VIDEOAI_WAN_MODE"] = "off"
        try:
            self.approve([shot(1), shot(2, "T2V")])
            self.assertEqual(self.render("denied")["status"], "blocked")
            result = self.render("accepted", allow_fallback=True)
            self.assertEqual(result["status"], "ready", result)
            first, second = result["result"]["scenes"]
            self.assertFalse(first["fallback_reason"])
            self.assertEqual(
                (second["requested_track"], second["actual_track"]), ("B", "A")
            )
            self.assertIn("disabled", second["fallback_reason"])
            self.assertEqual(self.render("denied-again")["status"], "blocked")
        finally:
            if old is None:
                del os.environ["VIDEOAI_WAN_MODE"]
            else:
                os.environ["VIDEOAI_WAN_MODE"] = old

    @unittest.skipUnless(
        LIVE and IMAGE and CLIP,
        "Opt in with verified Wan weights and two authorized references",
    )
    def test_real_mixed_video(self):
        self.approve(
            [
                shot(1),
                shot(2, "T2V"),
                shot(3, "I2V", self.asset(IMAGE)),
                shot(4, "V2V", self.asset(CLIP)),
            ],
            "hybrid",
        )
        result = self.render("neural")
        self.assertEqual(result["status"], "ready", result)
        report = result["result"]
        self.assertEqual(
            [s["actual_track"] for s in report["scenes"]], ["A", "B", "B", "B"]
        )
        self.assertEqual(report["report"]["duration_ms"], 8000)
        for expected, scene in zip(
            ["text", "first_frame", "source_video"], report["scenes"][1:], strict=True
        ):
            data = scene["metrics"]
            self.assertEqual(data["conditioning"], expected)
            self.assertGreater(data["mean_frame_delta"], 0)
        print(
            json.dumps({k: report[k] for k in ("sha256", "scenes", "report")}),
            flush=True,
        )
        retry = self.render("again", regenerate=1)
        self.assertEqual(
            [s["cached"] for s in retry["result"]["scenes"]], [False, True, True, True]
        )
