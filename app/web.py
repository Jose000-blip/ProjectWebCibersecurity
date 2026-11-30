from pathlib import Path

from fastapi.templating import Jinja2Templates
from sqlalchemy import select

from app.database import SessionLocal
from app.models.entities import CasoUsuarioDB


ROOT_DIR = Path(__file__).resolve().parent


def _soc_telemetry(_: object) -> dict:
    from datetime import datetime, timedelta

    with SessionLocal() as db:
        recent = db.scalars(
            select(CasoUsuarioDB).where(
                CasoUsuarioDB.estado == "Activo",
                CasoUsuarioDB.fecha_creacion >= datetime.now() - timedelta(hours=24),
            )
        ).all()
    urgent = sum(
        caso.severidad == "Alta"
        or caso.flair == "Urgente"
        or "ransomware" in (caso.etiquetas_ia or "").casefold()
        for caso in recent
    )
    ratio = urgent / len(recent) if recent else 0
    status = "CRÍTICO" if urgent >= 3 or ratio >= .6 else "ELEVADO" if urgent or ratio >= .25 else "NORMAL"
    status_class = {"CRÍTICO": "critical", "ELEVADO": "elevated", "NORMAL": "normal"}[status]
    return {"soc_alert_status": status, "soc_alert_class": status_class, "soc_recent_count": len(recent)}


templates = Jinja2Templates(
    directory=str(ROOT_DIR / "templates"),
    context_processors=[_soc_telemetry],
)


def wants_html(request) -> bool:
    accept = request.headers.get("accept", "")
    return "text/html" in accept and "application/json" not in accept
