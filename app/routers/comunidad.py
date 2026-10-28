from fastapi import APIRouter, HTTPException, Query
from typing import List, Optional
from app.models.comunidad import CasoUsuario, Solucion
from app.database import init_csv, leer_csv, escribir_csv, generar_id

router = APIRouter(prefix="/comunidad", tags=["Comunidad y Participación"])

ARCHIVO_CASOS = "casos.csv"
CAMPOS_CASOS = ["id", "usuario", "titulo", "experiencia", "etiquetas_ia"]

ARCHIVO_SOLUCIONES = "soluciones.csv"
# ¡Importante actualizar los campos aquí también!
CAMPOS_SOLUCIONES = ["id", "id_caso", "usuario", "consejo_o_solucion", "votos_utiles"]


@router.on_event("startup")
def startup():
    init_csv(ARCHIVO_CASOS, CAMPOS_CASOS)
    init_csv(ARCHIVO_SOLUCIONES, CAMPOS_SOLUCIONES)


# ... (MANTENER TUS ENDPOINTS POST/DELETE DE CASOS TAL COMO ESTABAN) ...

@router.get("/casos", response_model=List[CasoUsuario], summary="Listar y buscar casos con paginación")
def listar_casos(
        palabra_clave: Optional[str] = Query(None, description="Filtrar por palabra"),
        skip: int = Query(0, description="Registros a omitir (para paginación)", ge=0),
        limit: int = Query(10, description="Límite de registros a devolver", le=50)
):
    """Devuelve los casos con paginación y búsqueda integrada."""
    datos = leer_csv(ARCHIVO_CASOS)

    if palabra_clave:
        datos = [d for d in datos if
                 palabra_clave.lower() in d["experiencia"].lower() or palabra_clave.lower() in d["titulo"].lower()]

    # Aplicar Paginación
    return datos[skip: skip + limit]


# ... (MANTENER POST DE SOLUCIONES Y GET DE SOLUCIONES COMO ESTABAN) ...

@router.patch("/soluciones/{solucion_id}/votar", summary="Votar una solución como útil")
def votar_solucion(solucion_id: int):
    """Incrementa en 1 el contador de votos útiles de una solución."""
    datos = leer_csv(ARCHIVO_SOLUCIONES)

    for d in datos:
        if int(d["id"]) == solucion_id:
            # Incrementamos el voto
            votos_actuales = int(d.get("votos_utiles", 0))
            d["votos_utiles"] = votos_actuales + 1
            escribir_csv(ARCHIVO_SOLUCIONES, CAMPOS_SOLUCIONES, datos)
            return {"mensaje": "Voto registrado exitosamente", "solucion": d}

    raise HTTPException(status_code=404, detail="Solución no encontrada")