from contextlib import asynccontextmanager
from fastapi import FastAPI, Depends, Request
from fastapi.staticfiles import StaticFiles
from .api import calls, analytics
from .api.auth import authorized
from .api.livekit import missing_settings
from .api.appointments import router as appt_router
from .api.crm import router as crm_router
from . import config
from .database import init
from .agents.graph import graph

@asynccontextmanager
async def lifespan(app):
    init()
    graph()
    yield

app = FastAPI(title="FlowCRM Voice Agent", lifespan=lifespan)

@app.middleware("http")
async def no_api_cache(request: Request, call_next):
    response = await call_next(request)
    if request.url.path.startswith("/api/"):
        response.headers["Cache-Control"] = "no-store"
    return response

@app.get("/api/health")
def health():
    return {"status":"ok", "access":config.WORKSPACE_ACCESS}

@app.get("/api/workspace", dependencies=[Depends(authorized)])
def workspace():
    return {"access": config.WORKSPACE_ACCESS,
            "voice_configured": config.LIVE and not missing_settings()}

app.include_router(calls.router,prefix="/api",dependencies=[Depends(authorized)])
app.include_router(analytics.router,prefix="/api",dependencies=[Depends(authorized)])
app.include_router(appt_router,prefix="/api",dependencies=[Depends(authorized)])
app.include_router(crm_router,prefix="/api",dependencies=[Depends(authorized)])
dist = config.ROOT / "frontend" / "dist"
if dist.is_dir():
    app.mount("/",StaticFiles(directory=dist,html=True),name="frontend")
