"""UI routes for serving the web interface."""

from fastapi import APIRouter, Request
from fastapi.responses import HTMLResponse
from fastapi.templating import Jinja2Templates

router = APIRouter()
templates = Jinja2Templates(directory="app/templates")


@router.get("/", response_class=HTMLResponse)
async def index(request: Request) -> HTMLResponse:
    """
    Serve the main UI page.

    Args:
        request: FastAPI request object

    Returns:
        Rendered HTML template
    """
    return templates.TemplateResponse("index.html", {"request": request})
