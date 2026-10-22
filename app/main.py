from fastapi import FastAPI
from sqlmodel import SQLModel
from app.database import engine

# Importar los routers
from app.routers import informacion, comunidad

# Asegurarnos de que SQLModel conozca las tablas antes de crearlas
from app.models.informacion import InfoItem
from app.models.comunidad import CasoUsuario, Solucion

app = FastAPI(
    title="Alpha - Plataforma de Ciberseguridad",
    description="API estructurada con SQLModel para el proyecto de ciberseguridad.",
    version="0.2.0"
)

@app.on_event("startup")
def on_startup():
    # Esto crea el archivo ciberseguridad.db y las tablas si no existen
    SQLModel.metadata.create_all(engine)

# Conectar los módulos (Routers)
app.include_router(informacion.router)
app.include_router(comunidad.router)

@app.get("/", tags=["Raíz"])
def root():
    return {"mensaje": "API de Ciberseguridad activa. Visita /docs para probarla."}