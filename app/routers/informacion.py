from fastapi import APIRouter, HTTPException
from typing import List
from app.models.informacion import InfoItem
from app.database import init_csv, leer_csv, escribir_csv, generar_id

router = APIRouter(prefix="/informacion", tags=["Módulo Informativo"])
ARCHIVO = "informacion.csv"
CAMPOS = ["id", "titulo", "descripcion", "categoria"]

# Inicialización directa
init_csv(ARCHIVO, CAMPOS)

@router.post("/", response_model=InfoItem)
def crear_informacion(item: InfoItem):
    datos = leer_csv(ARCHIVO)
    item.id = generar_id(datos)
    datos.append(item.model_dump())
    escribir_csv(ARCHIVO, CAMPOS, datos)
    return item

@router.get("/{categoria}", response_model=List[InfoItem])
def obtener_informacion(categoria: str):
    datos = leer_csv(ARCHIVO)
    resultados = [item for item in datos if item["categoria"].lower() == categoria.lower()]
    if not resultados:
        raise HTTPException(status_code=404, detail="Categoría sin datos o no encontrada.")
    return resultados