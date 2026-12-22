"""Serve the built web application and API from one local process."""

from pathlib import Path

from fastapi.staticfiles import StaticFiles

from .main import app

web_dist = Path(__file__).resolve().parents[4] / "apps" / "web" / "dist"
app.mount("/", StaticFiles(directory=web_dist, html=True), name="web")
