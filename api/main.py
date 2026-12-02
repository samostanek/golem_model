"""HTTP API between the web console (frontend/) and the GOLEM 0D model.

    uvicorn api.main:app --reload          # API on :8000 (frontend dev server: cd frontend && npm run dev)
    uvicorn api.main:app                   # after `npm run build`: API + console on :8000

Routes are under /api; the built console (frontend/dist) is served at /. The model never touches the machine.
"""
from pathlib import Path

from fastapi import FastAPI, Request
from fastapi.responses import FileResponse, JSONResponse
from fastapi.middleware.gzip import GZipMiddleware
from fastapi.staticfiles import StaticFiles

from . import core
from .schemas import CommandRequest, MonteCarloRequest, ReplayRequest

app = FastAPI(title="GOLEM discharge model API", version="1.0")
app.add_middleware(GZipMiddleware, minimum_size=2000)


@app.exception_handler(core.BadRequest)
def _bad_request(request: Request, exc: core.BadRequest):
    return JSONResponse(status_code=422, content={"detail": str(exc)})


@app.get("/api/health")
def health():
    return core.health()


@app.get("/api/sessions")
def sessions():
    return core.list_sessions()


@app.get("/api/sessions/{number}/shots")
def session_shots(number: int):
    return core.session_shots(number)


@app.get("/api/params")
def params():
    return core.list_params()


@app.post("/api/parse")
def parse(req: CommandRequest):
    return core.parse_command(req.command, req.session.config())


@app.post("/api/simulate")
def simulate(req: CommandRequest):
    return core.simulate(req.command, req.session.config())


@app.post("/api/montecarlo")
def montecarlo(req: MonteCarloRequest):
    return core.montecarlo(req.command, req.session.config(), n=req.n, seed=req.seed)


@app.get("/api/shots/{number}")
def shot(number: int):
    return core.measured(number)


@app.post("/api/shots/{number}/replay")
def replay(number: int, req: ReplayRequest | None = None):
    return core.replay(number, (req or ReplayRequest()).session.config())


DIST = Path(__file__).resolve().parent.parent / "frontend" / "dist"
if DIST.is_dir():
    app.mount("/assets", StaticFiles(directory=DIST / "assets"), name="assets")

    @app.get("/{path:path}", include_in_schema=False)
    def console(path: str):
        if path.startswith("api/"):
            return JSONResponse(status_code=404, content={"detail": "Not Found"})
        f = (DIST / path).resolve()
        if path and f.is_file() and DIST in f.parents:
            return FileResponse(f)
        return FileResponse(DIST / "index.html")
