from fastapi import FastAPI

# Importar los routers
from app.routers import informacion, comunidad, ia, estadisticas
from app.routers import informacion, comunidad, ia

app = FastAPI(
    title="MVP - Plataforma de Ciberseguridad",
    description="API estructurada usando Pydantic y persistencia en CSV para el MVP.",
    version="1.0.0-MVP"
)

# Conectar los módulos
app.include_router(informacion.router)
app.include_router(comunidad.router)
app.include_router(ia.router)
app.include_router(estadisticas.router)

@app.get("/", tags=["Raíz"])
def root():
    return {"mensaje": "API de Ciberseguridad activa con base de datos en CSV. Visita /docs"}