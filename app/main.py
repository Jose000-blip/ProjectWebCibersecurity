from fastapi import FastAPI

from fastapi import FastAPI
from app.routers import informacion, comunidad, estadisticas
# Si tienes ia.py, descomenta la siguiente línea:
# from app.routers import ia

tags_metadata = [
    {
        "name": "Comunidad y Participación",
        "description": "Gestiona los reportes de incidentes de los usuarios y soluciones.",
    },
    {
        "name": "Módulo Informativo",
        "description": "Base de conocimiento de vulnerabilidades y defensas.",
    },
    {
        "name": "Métricas del Sistema",
        "description": "Estadísticas globales de la plataforma basadas en CSV.",
    }
]

app = FastAPI(
    title="API - Proyecto Web de Ciberseguridad",
    description="API interactiva para educación y prevención de amenazas.",
    version="1.1.0-Beta",
    openapi_tags=tags_metadata
)

app.include_router(comunidad.router)
app.include_router(informacion.router)
app.include_router(estadisticas.router)
# app.include_router(ia.router) # Descomenta si usas el módulo RAG simulado

@app.get("/", tags=["Estado del Sistema"])
def root():
    return {
        "sistema": "Operativo",
        "persistencia": "CSV (casos.csv, informacion.csv, soluciones.csv)",
        "mensaje": "El MVP está en línea. Visita /docs"
    }