"""Authenticated HTTP API. Share only a pinned TLS endpoint on a private LAN."""

import hashlib
import secrets
import tempfile
import threading
import time
from contextlib import asynccontextmanager

from fastapi import Depends, FastAPI, Header, Request
from fastapi.responses import FileResponse, JSONResponse
from starlette.concurrency import run_in_threadpool

from backend.cli import capabilities
from backend.contracts import Contract, JobRequest, Plan, Problem, Project, Revision
from pipeline.jobs import Jobs
from pipeline.media import MAX_BYTES
from pipeline.store import Store, identifier
from skills.registry import SKILLS


class Pair(Contract):
    code: str


def token_hash(token):
    return hashlib.sha256(token.encode()).hexdigest()


class Access:
    def __init__(self, store):
        self.store = store
        self.local = secrets.token_urlsafe(32)
        self.lock = threading.Lock()
        self.pending = None

    def issue(self):
        code = secrets.token_hex(6)
        with self.lock:
            self.pending = (code, time.monotonic() + 120)
        return code

    def consume(self, code):
        with self.lock:
            if (
                not self.pending
                or time.monotonic() > self.pending[1]
                or not secrets.compare_digest(self.pending[0].encode(), code.encode())
            ):
                raise Problem("Invalid or expired pairing code", 403)
            self.pending = None
        device, token = identifier(), secrets.token_urlsafe(32)
        with self.store.db(True) as c:
            c.execute("INSERT INTO devices VALUES(?,?)", (device, token_hash(token)))
        return {"device_id": device, "access_token": token}

    def who(self, authorization: str = Header(default="")):
        if not authorization.startswith("Bearer "):
            raise Problem("Bearer token required", 401)
        token = authorization[7:]
        if secrets.compare_digest(token.encode(), self.local.encode()):
            return "local"
        with self.store.db() as c:
            row = c.execute(
                "SELECT id FROM devices WHERE token_hash=?", (token_hash(token),)
            ).fetchone()
        if not row:
            raise Problem("Unknown device", 401)
        return row["id"]


def create_app(folder):
    store = Store(folder)
    queue = Jobs(store)
    auth = Access(store)

    @asynccontextmanager
    async def lifespan(app):
        with queue:
            yield

    app = FastAPI(
        title="Video.ai",
        version="0.3.0",
        lifespan=lifespan,
        docs_url=None,
        redoc_url=None,
        openapi_url=None,
    )
    app.state.access = auth

    @app.exception_handler(Problem)
    async def problem(request, exc):
        return JSONResponse(status_code=exc.code, content={"detail": str(exc)})

    @app.exception_handler(TimeoutError)
    async def timeout(request, exc):
        return JSONResponse(
            status_code=504, content={"detail": "Local operation timed out"}
        )

    @app.middleware("http")
    async def limit(request, call_next):
        length = request.headers.get("content-length", "")
        if request.method in ("POST", "PUT"):
            if not length.isdecimal() or len(length) > 12:
                return JSONResponse(
                    status_code=411, content={"detail": "Content-Length required"}
                )
            maximum = MAX_BYTES if request.url.path == "/v1/assets" else 65536
            if int(length) > maximum:
                return JSONResponse(
                    status_code=413, content={"detail": "Request too large"}
                )
        response = await call_next(request)
        response.headers["Cache-Control"] = "no-store"
        return response

    @app.post("/v1/pair")
    def pair(body: Pair):
        return auth.consume(body.code)

    @app.delete("/v1/devices/{device_id}")
    def revoke(device_id: str, owner=Depends(auth.who)):
        if owner != "local":
            raise Problem("Host only", 403)
        with store.db(True) as c:
            removed = c.execute("DELETE FROM devices WHERE id=?", (device_id,)).rowcount
        return {"revoked": bool(removed)}

    @app.get("/v1/capabilities")
    def info(owner=Depends(auth.who)):
        return capabilities(store.root)

    @app.get("/v1/projects/{pid}/jobs")
    def history(pid: str, owner=Depends(auth.who)):
        store.project(owner, pid)
        with store.db() as c:
            return [
                dict(row)
                for row in c.execute(
                    "SELECT id AS job_id,state AS status,done AS completed,error FROM jobs WHERE project=? ORDER BY rowid DESC",
                    (pid,),
                )
            ]

    @app.post("/v1/projects", status_code=201)
    def create(project: Project, owner=Depends(auth.who)):
        return {"project_id": store.create(owner, project)}

    @app.get("/v1/projects")
    def projects(owner=Depends(auth.who)):
        with store.db() as c:
            return [
                {
                    "project_id": r[0],
                    "idea": Project.model_validate_json(r[1]).idea,
                    "revision": r[2],
                }
                for r in c.execute(
                    "SELECT id,spec,current_rev FROM projects WHERE owner=? ORDER BY rowid DESC",
                    (owner,),
                )
            ]

    @app.post("/v1/assets", status_code=201)
    async def upload(
        project_id: str,
        request: Request,
        description: str = "",
        owner=Depends(auth.who),
    ):
        store.project(owner, project_id)
        with tempfile.SpooledTemporaryFile(
            max_size=1048576, dir=store.root / "work"
        ) as f:
            async for chunk in request.stream():
                if f.tell() + len(chunk) > MAX_BYTES:
                    raise Problem("Exceeded upload limit", 413)
                f.write(chunk)
            f.seek(0)
            aid = await run_in_threadpool(
                store.ingest, owner, project_id, f, description
            )
        return {"asset_id": aid, **store.assets(project_id)[aid]}

    @app.get("/v1/projects/{pid}/assets")
    def assets(pid: str, owner=Depends(auth.who)):
        store.project(owner, pid)
        return store.assets(pid)

    @app.post("/v1/projects/{pid}/plans", status_code=201)
    def direct(pid: str, owner=Depends(auth.who)):
        return store.save(owner, pid)

    @app.get("/v1/plans/{pid}")
    def latest(pid: str, owner=Depends(auth.who)):
        plan, approved = store.plan(owner, pid)
        return {"plan": plan, "approved": approved}

    @app.put("/v1/plans/{pid}")
    def edit(pid: str, plan: Plan, owner=Depends(auth.who)):
        return store.save(owner, pid, plan)

    @app.post("/v1/plans/{pid}/approve")
    def approve(pid: str, body: Revision, owner=Depends(auth.who)):
        plan = store.approve(owner, pid, body.revision)
        return {
            "approved": plan.revision,
            "commands": SKILLS["track_router_skill"](plan, store.assets(pid)),
        }

    @app.post("/v1/jobs", status_code=202)
    def start(body: JobRequest, owner=Depends(auth.who)):
        return {"job_id": queue.submit(owner, body)}

    @app.get("/v1/jobs/{jid}")
    def status(jid: str, owner=Depends(auth.who)):
        return queue.get(owner, jid)

    @app.post("/v1/jobs/{jid}/cancel")
    def cancel(jid: str, owner=Depends(auth.who)):
        return queue.cancel(owner, jid)

    @app.post("/v1/jobs/{jid}/scenes/{scene}/retry", status_code=202)
    def retry(jid: str, scene: int, owner=Depends(auth.who)):
        previous = queue.get(owner, jid)
        if previous["status"] not in ("ready", "failed", "cancelled", "blocked"):
            raise Problem("Wait for the current job to finish", 409)
        req = JobRequest.model_validate(
            {**previous["request"], "request_key": identifier(), "regenerate": scene}
        )
        return {"job_id": queue.submit(owner, req)}

    @app.get("/v1/artifacts/{jid}")
    def download(jid: str, kind: str = "video", owner=Depends(auth.who)):
        info = queue.get(owner, jid)
        if info["status"] != "ready" or kind not in ("video", "captions"):
            raise Problem("Artifact unavailable", 404)
        name = "video.mp4" if kind == "video" else "captions.srt"
        path = store.root / "output" / jid / name
        if not path.is_file():
            raise Problem("Artifact missing", 404)
        return FileResponse(
            path,
            filename=name,
            media_type="video/mp4" if kind == "video" else "application/x-subrip",
        )

    return app
