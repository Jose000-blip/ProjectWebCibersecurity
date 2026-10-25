from fastapi import FastAPI
from sqlmodel import SQLModel
from app.database import engine

# Importar los routers (los módulos de tu sistema)
from app.routers import informacion, comunidad, auditoria, ia

# Importar todos los modelos para que SQLModel los reconozca al iniciar

from app.models.informacion import InfoItem
from app.models.comunidad import CasoUsuario, Solucion
from app.models.auditoria import Auditoria

app = FastAPI(
    title="Alpha - Plataforma de Ciberseguridad",
    description="""
    API estructurada para el proyecto de ciberseguridad.

    Características de esta versión Alpha:
    - Base de datos relacional (SQLite + SQLModel).
    - Participación ciudadana (Casos y Soluciones).
    - Módulos informativos (Ataques, Herramientas, Auditorías).
    - Simulación de RAG (Motor de IA autónomo).
    """,
    version="1.0.0-Alpha"
)


@app.on_event("startup")
def on_startup():
    # Crea el archivo ciberseguridad.db y las tablas si no existen
    SQLModel.metadata.create_all(engine)

# CONEXIÓN DE MÓDULOS (ROUTERS)
app.include_router(informacion.router)
app.include_router(comunidad.router)
app.include_router(auditoria.router)
app.include_router(ia.router)


# ENDPOINT RAÍZ (Verificación de estado)
@app.get("/", tags=["Estado del Sistema"])
def root():
    return {
        "mensaje": "¡API de Ciberseguridad activa y funcionando!",
        "estado": "Operativo",
        "documentacion": "Visita http://127.0.0.1:8000/docs para interactuar con la plataforma."
    }