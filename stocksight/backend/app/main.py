import asyncio
import logging
from contextlib import asynccontextmanager
from pathlib import Path

from fastapi import FastAPI, HTTPException
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import FileResponse
from fastapi.staticfiles import StaticFiles

from app.config import get_settings
from app.db import init_db
from app.routers import auth, market
from app.schemas import HealthResponse
from app.services import daily_predictions

logging.basicConfig(level=logging.INFO, format="%(asctime)s - %(name)s - %(levelname)s - %(message)s")
logger = logging.getLogger(__name__)
settings = get_settings()

init_db()


@asynccontextmanager
async def lifespan(app: FastAPI):
    logger.info("Starting MarketMag API server")
    task = None
    if settings.enable_scheduler:
        task = asyncio.create_task(daily_predictions.scheduler_loop())
    yield
    if task:
        task.cancel()
    logger.info("Shutting down MarketMag API server")


app = FastAPI(
    title="MarketMag API",
    description="Stock data from Yahoo Finance and educational AI price forecasts",
    version="2.0.0",
    lifespan=lifespan,
)

app.add_middleware(
    CORSMiddleware,
    allow_origins=list({settings.frontend_url, "http://localhost:5173", "http://127.0.0.1:5173"}),
    allow_credentials=True,
    allow_methods=["GET", "POST", "PUT", "PATCH", "DELETE"],
    allow_headers=["Content-Type"],
)

app.include_router(auth.router)
app.include_router(auth.prefs_router)
app.include_router(market.router)


@app.get("/api/health", response_model=HealthResponse)
def health_check():
    return HealthResponse(status="ok")


# Serve the production frontend build (frontend/dist) when it exists, so one server runs the whole site.
DIST = Path(__file__).resolve().parents[2] / "frontend" / "dist"
if DIST.is_dir():
    app.mount("/assets", StaticFiles(directory=DIST / "assets"), name="assets")

    @app.get("/{full_path:path}", include_in_schema=False)
    def spa(full_path: str):
        if full_path.startswith("api/"):
            raise HTTPException(status_code=404, detail="Not found")
        candidate = (DIST / full_path).resolve()
        if full_path and candidate.is_file() and DIST in candidate.parents:
            return FileResponse(candidate)
        return FileResponse(DIST / "index.html")


if __name__ == "__main__":
    import uvicorn

    uvicorn.run("app.main:app", host=settings.backend_host, port=settings.backend_port, reload=True)
