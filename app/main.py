from contextlib import asynccontextmanager

from fastapi import Depends, FastAPI, HTTPException, Request
from fastapi.exceptions import RequestValidationError
from fastapi.responses import JSONResponse
from fastapi.staticfiles import StaticFiles
from sqlalchemy import or_, select
from sqlalchemy.orm import Session

from app.database import get_db, seed_database
from app.models.entities import CasoUsuarioDB, InfoItemDB, SolucionDB
from app.routers import comunidad, estadisticas, ia, informacion
from app.web import ROOT_DIR, templates, wants_html


@asynccontextmanager
async def lifespan(_: FastAPI):
    seed_database()
    yield


app = FastAPI(
    title="Plataforma Web Interactiva de Ciberseguridad",
    description="Comunidad, conocimiento y análisis preventivo de incidentes de ciberseguridad.",
    version="2.0.0",
    lifespan=lifespan,
)
app.mount("/static", StaticFiles(directory=str(ROOT_DIR / "static")), name="static")
app.include_router(comunidad.router)
app.include_router(informacion.router)
app.include_router(estadisticas.router)
app.include_router(ia.router)


@app.exception_handler(HTTPException)
async def http_exception_handler(request: Request, exc: HTTPException):
    if wants_html(request):
        return templates.TemplateResponse(
            request=request,
            name="error.html",
            context={"status_code": exc.status_code, "message": exc.detail},
            status_code=exc.status_code,
        )
    return JSONResponse(status_code=exc.status_code, content={"detail": exc.detail})


@app.exception_handler(RequestValidationError)
async def validation_exception_handler(request: Request, exc: RequestValidationError):
    if wants_html(request):
        return templates.TemplateResponse(
            request=request,
            name="error.html",
            context={"status_code": 422, "message": "Los datos enviados no superan la validación."},
            status_code=422,
        )
    return JSONResponse(status_code=422, content={"detail": exc.errors()})


@app.get("/", tags=["Inicio"])
def root(request: Request, db: Session = Depends(get_db)):
    if wants_html(request):
        casos = db.scalars(
            select(CasoUsuarioDB)
            .where(CasoUsuarioDB.estado == "Activo")
            .order_by(CasoUsuarioDB.fecha_creacion.desc())
            .limit(3)
        ).all()
        metrics = estadisticas.construir_metricas(db)
        return templates.TemplateResponse(
            request=request, name="index.html", context={"casos": casos, "metricas": metrics}
        )
    return {
        "sistema": "Operativo",
        "persistencia": "SQLAlchemy (DATABASE_URL; SQLite local por defecto)",
        "mensaje": "Plataforma de ciberseguridad en línea. Visita /docs para la API.",
    }


@app.get("/comunidad", include_in_schema=False)
def pagina_comunidad(request: Request, db: Session = Depends(get_db)):
    casos = db.scalars(
        select(CasoUsuarioDB).where(CasoUsuarioDB.estado == "Activo").order_by(CasoUsuarioDB.id.desc())
    ).all()
    return templates.TemplateResponse(
        request=request, name="comunidad.html",
        context={
            "casos": casos,
            "historico": False,
            "filtros": {"palabra_clave": "", "categoria": "", "estado": "Activo"},
        },
    )


@app.get("/dashboard", include_in_schema=False)
def pagina_dashboard(request: Request, db: Session = Depends(get_db)):
    return templates.TemplateResponse(
        request=request, name="dashboard.html",
        context={"metricas": estadisticas.construir_metricas(db)},
    )


@app.get("/ia", include_in_schema=False)
def pagina_ia(request: Request):
    return templates.TemplateResponse(request=request, name="ia.html", context={"resultado": None, "texto": ""})


@app.get("/buscar", include_in_schema=False)
def buscar(q: str, request: Request, db: Session = Depends(get_db)):
    query = q.strip()
    if not query:
        raise HTTPException(status_code=422, detail="Escribe un término para buscar.")
    pattern = f"%{query}%"
    casos = db.scalars(
        select(CasoUsuarioDB).where(
            CasoUsuarioDB.estado == "Activo",
            or_(
                CasoUsuarioDB.titulo.ilike(pattern),
                CasoUsuarioDB.experiencia.ilike(pattern),
                CasoUsuarioDB.etiquetas_ia.ilike(pattern),
            ),
        )
    ).all()
    items = db.scalars(
        select(InfoItemDB).where(
            or_(InfoItemDB.titulo.ilike(pattern), InfoItemDB.descripcion.ilike(pattern))
        )
    ).all()
    solutions = db.scalars(
        select(SolucionDB)
        .join(CasoUsuarioDB, SolucionDB.id_caso == CasoUsuarioDB.id)
        .where(
            SolucionDB.estado == "Activo",
            CasoUsuarioDB.estado == "Activo",
            SolucionDB.consejo_o_solucion.ilike(pattern),
        )
    ).all()
    if wants_html(request):
        return templates.TemplateResponse(
            request=request, name="buscar.html",
            context={"q": query, "casos": casos, "items": items, "soluciones": solutions},
        )
    return {
        "consulta": query,
        "casos": [dict(id=c.id, titulo=c.titulo, etiquetas_ia=c.etiquetas_ia) for c in casos],
        "soluciones": [
            dict(id=s.id, id_caso=s.id_caso, usuario=s.usuario, consejo_o_solucion=s.consejo_o_solucion)
            for s in solutions
        ],
        "articulos": [dict(id=i.id, titulo=i.titulo, categoria=i.categoria) for i in items],
    }
