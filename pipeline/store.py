"""One independent SQLite connection per transaction, including worker calls."""

from contextlib import contextmanager
from pathlib import Path
import sqlite3
import hashlib
import json
import os
import tempfile
import uuid

from backend.contracts import Project, Plan, Problem
from pipeline import media
from skills.registry import SKILLS


def identifier():
    return uuid.uuid4().hex


def digest(path):
    with path.open("rb") as src:
        return hashlib.file_digest(src, "sha256").hexdigest()


class Store:
    def __init__(self, folder):
        self.root = Path(folder).resolve()
        self.root.mkdir(parents=True, exist_ok=True, mode=0o700)
        for name in ("assets", "work", "cache", "output"):
            (self.root / name).mkdir(exist_ok=True)
        with self.db() as c:
            c.execute("PRAGMA journal_mode=WAL")
            c.executescript("""
            CREATE TABLE IF NOT EXISTS projects(
              id TEXT PRIMARY KEY, owner TEXT, spec TEXT, current_rev INTEGER DEFAULT 0);
            CREATE TABLE IF NOT EXISTS assets(
              id TEXT PRIMARY KEY, project TEXT, digest TEXT, data TEXT, UNIQUE(project,digest));
            CREATE TABLE IF NOT EXISTS plans(
              project TEXT, revision INTEGER, data TEXT, approved INTEGER DEFAULT 0,
              PRIMARY KEY(project,revision));
            CREATE TABLE IF NOT EXISTS jobs(
              id TEXT PRIMARY KEY, project TEXT, key TEXT, data TEXT, state TEXT, done INTEGER DEFAULT 0,
              result TEXT, error TEXT, UNIQUE(project,key));
            CREATE TABLE IF NOT EXISTS events(
              seq INTEGER PRIMARY KEY, job TEXT, at TEXT DEFAULT CURRENT_TIMESTAMP, message TEXT);
            CREATE TABLE IF NOT EXISTS devices(
              id TEXT PRIMARY KEY, token_hash TEXT UNIQUE);
            """)

    @contextmanager
    def db(self, write=False):
        c = sqlite3.connect(self.root / "studio.sqlite", timeout=10)
        c.row_factory = sqlite3.Row
        try:
            with c:
                if write:
                    c.execute("BEGIN IMMEDIATE")
                yield c
        finally:
            c.close()

    def create(self, owner, spec: Project):
        pid = identifier()
        with self.db(True) as c:
            c.execute(
                "INSERT INTO projects(id,owner,spec) VALUES(?,?,?)",
                (pid, owner, spec.model_dump_json()),
            )
        return pid

    def project(self, owner, pid):
        with self.db() as c:
            row = c.execute(
                "SELECT * FROM projects WHERE owner=? AND id=?", (owner, pid)
            ).fetchone()
        if not row:
            raise Problem("Project not found", 404)
        return Project.model_validate_json(row["spec"]), row["current_rev"]

    def assets(self, pid):
        with self.db() as c:
            return {
                r["id"]: dict(json.loads(r["data"]), sha256=r["digest"])
                for r in c.execute(
                    "SELECT * FROM assets WHERE project=? ORDER BY rowid", (pid,)
                )
            }

    def ingest(self, owner, pid, stream, description=""):
        self.project(owner, pid)
        with tempfile.TemporaryDirectory(dir=self.root / "work") as tmp:
            path = Path(tmp) / "input"
            with path.open("wb") as dst:
                while chunk := stream.read(1048576):
                    if dst.tell() + len(chunk) > media.MAX_BYTES:
                        raise Problem("File exceeds 128 MiB", 413)
                    dst.write(chunk)
            if not path.stat().st_size:
                raise Problem("Empty file")
            info = media.inspect(path)
            info["description"] = description[:180]
            sha = digest(path)
            aid = identifier()
            with self.db(True) as c:
                old = c.execute(
                    "SELECT id FROM assets WHERE project=? AND digest=?", (pid, sha)
                ).fetchone()
                if old:
                    return old["id"]
                if (
                    c.execute(
                        "SELECT count(*) FROM assets WHERE project=?", (pid,)
                    ).fetchone()[0]
                    >= 16
                ):
                    raise Problem("Maximum 16 assets per project", 413)
                os.replace(path, self.root / "assets" / aid)
                c.execute(
                    "INSERT INTO assets VALUES(?,?,?,?)",
                    (aid, pid, sha, json.dumps(info)),
                )
            return aid

    def plan(self, owner, pid, rev=None):
        _, current = self.project(owner, pid)
        with self.db() as c:
            row = c.execute(
                "SELECT data,approved FROM plans WHERE project=? AND revision=?",
                (pid, current if rev is None else rev),
            ).fetchone()
        if not row:
            raise Problem("Plan not found", 404)
        return Plan.model_validate_json(row[0]), bool(row[1])

    def save(self, owner, pid, edited=None):
        spec, current = self.project(owner, pid)
        assets = self.assets(pid)
        if edited is None:
            draft = SKILLS["script_writer_skill"](spec, assets)
            plan = SKILLS["storyboard_skill"](pid, spec, draft, assets, current + 1)
        else:
            if edited.project_id != pid or edited.revision != current or not current:
                raise Problem("Stale or invalid project revision", 409)
            plan = edited.model_copy(update={"revision": current + 1})
        SKILLS["track_router_skill"](plan, assets)
        with self.db(True) as c:
            updated = c.execute(
                "UPDATE projects SET current_rev=? WHERE id=? AND current_rev=?",
                (current + 1, pid, current),
            )
            if updated.rowcount != 1:
                raise Problem("Another edit won the race", 409)
            c.execute(
                "INSERT INTO plans(project,revision,data) VALUES(?,?,?)",
                (pid, current + 1, plan.model_dump_json()),
            )
        return plan

    def approve(self, owner, pid, revision):
        self.project(owner, pid)
        with self.db(True) as c:
            updated = c.execute(
                """UPDATE plans SET approved=1 WHERE project=? AND revision=?
                AND revision=(SELECT current_rev FROM projects WHERE id=?)""",
                (pid, revision, pid),
            )
            if not updated.rowcount:
                raise Problem("Approve the latest revision only", 409)
        return self.plan(owner, pid, revision)[0]
