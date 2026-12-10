"""Serve the built React app and API under the same origin."""

import os
from pathlib import Path

from starlette.exceptions import HTTPException
from starlette.staticfiles import StaticFiles

from .main import app


class FrontendFiles(StaticFiles):
    async def get_response(self, path, scope):
        requested_path = Path(path)
        section = next(iter(requested_path.parts), "")
        if section == "api":
            raise HTTPException(status_code=404)
        try:
            return await super().get_response(path, scope)
        except HTTPException as exc:
            if exc.status_code != 404 or section == "assets" or requested_path.suffix:
                raise
            return await super().get_response("index.html", scope)


app.mount(
    "/",
    FrontendFiles(
        directory=os.getenv("WEB_DIST", str(Path(__file__).resolve().parents[1] / "web")),
        html=True,
    ),
    name="frontend",
)
