from fastapi import APIRouter, HTTPException
from typing import List
from app.models.comunidad import CasoUsuario, Solucion
from app.database import init_csv, leer_csv, escribir_csv, generar_id

router = APIRouter(prefix="/comunidad", tags=["Comunidad"])

ARCHIVO_CASOS = "casos.csv"
CAMPOS_CASOS = ["id", "usuario", "titulo", "experiencia", "etiquetas_ia"]
init_csv(ARCHIVO_CASOS, CAMPOS_CASOS)


@router.post("/casos", response_model=CasoUsuario)
def publicar_experiencia(caso: CasoUsuario):
    # Simulación de IA básica
    etiquetas = []
    if "correo" in caso.experiencia.lower():
        etiquetas.append("Phishing")
    caso.etiquetas_ia = ",".join(etiquetas)

    datos = leer_csv(ARCHIVO_CASOS)
    caso.id = generar_id(datos)
    datos.append(caso.model_dump())
    escribir_csv(ARCHIVO_CASOS, CAMPOS_CASOS, datos)
    return caso


@router.get("/casos", response_model=List[CasoUsuario])
def listar_casos():
    return leer_csv(ARCHIVO_CASOS)