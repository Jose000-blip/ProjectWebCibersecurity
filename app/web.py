from pathlib import Path

from fastapi.templating import Jinja2Templates


ROOT_DIR = Path(__file__).resolve().parent
templates = Jinja2Templates(directory=str(ROOT_DIR / "templates"))


def wants_html(request) -> bool:
    accept = request.headers.get("accept", "")
    return "text/html" in accept and "application/json" not in accept
