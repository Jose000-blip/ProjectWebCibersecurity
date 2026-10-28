from fastapi import APIRouter, HTTPException, Query
from typing import List, Optional
from app.models.comunidad import CasoUsuario, Solucion
from app.database import init_csv, leer_csv, escribir_csv, generar_id

router = APIRouter(prefix="/comunidad", tags=["Comunidad y Participación"])

ARCHIVO_CASOS = "casos.csv"
CAMPOS_CASOS = ["id", "usuario", "titulo", "experiencia", "etiquetas_ia"]

ARCHIVO_SOLUCIONES = "soluciones.csv"
CAMPOS_SOLUCIONES = ["id", "id_caso", "usuario", "consejo_o_solucion", "votos_utiles"]

# Inicialización directa para evitar el DeprecationWarning
init_csv(ARCHIVO_CASOS, CAMPOS_CASOS)
init_csv(ARCHIVO_SOLUCIONES, CAMPOS_SOLUCIONES)


@router.post("/casos", response_model=CasoUsuario, summary="Publicar un nuevo caso")
def publicar_experiencia(caso: CasoUsuario):
    etiquetas = []
    texto = caso.experiencia.lower()
    if "correo" in texto or "enlace" in texto:
        etiquetas.append("Phishing")
    if "tarjeta" in texto or "banco" in texto:
        etiquetas.append("Fraude Financiero")

    caso.etiquetas_ia = ", ".join(etiquetas) if etiquetas else "Amenaza Genérica"

    # IMPORTANTE: Generar el ID antes de guardar
    datos = leer_csv(ARCHIVO_CASOS)
    caso.id = generar_id(datos)
    datos.append(caso.model_dump())
    escribir_csv(ARCHIVO_CASOS, CAMPOS_CASOS, datos)
    return caso


@router.get("/casos", response_model=List[CasoUsuario], summary="Listar y buscar casos con paginación")
def listar_casos(
        palabra_clave: Optional[str] = Query(None, description="Filtrar por palabra"),
        skip: int = Query(0, description="Registros a omitir (para paginación)", ge=0),
        limit: int = Query(10, description="Límite de registros a devolver", le=50)
):
    datos = leer_csv(ARCHIVO_CASOS)
    if palabra_clave:
        datos = [d for d in datos if
                 palabra_clave.lower() in d["experiencia"].lower() or palabra_clave.lower() in d["titulo"].lower()]
    return datos[skip: skip + limit]


@router.delete("/casos/{caso_id}", summary="Eliminar un caso")
def eliminar_caso(caso_id: int):
    datos = leer_csv(ARCHIVO_CASOS)
    datos_filtrados = [d for d in datos if int(d["id"]) != caso_id]
    if len(datos) == len(datos_filtrados):
        raise HTTPException(status_code=404, detail="Caso no encontrado")
    escribir_csv(ARCHIVO_CASOS, CAMPOS_CASOS, datos_filtrados)
    return {"mensaje": f"Caso {caso_id} eliminado correctamente."}


@router.post("/soluciones", response_model=Solucion, summary="Aportar una solución a un caso")
def aportar_solucion(solucion: Solucion):
    casos = leer_csv(ARCHIVO_CASOS)
    if not any(int(c["id"]) == solucion.id_caso for c in casos):
        raise HTTPException(status_code=404, detail="El ID del caso especificado no existe.")

    datos = leer_csv(ARCHIVO_SOLUCIONES)
    solucion.id = generar_id(datos)  # Generar el ID de la solución
    datos.append(solucion.model_dump())
    escribir_csv(ARCHIVO_SOLUCIONES, CAMPOS_SOLUCIONES, datos)
    return solucion


@router.get("/casos/{caso_id}/soluciones", summary="Ver soluciones de un caso")
def ver_soluciones(caso_id: int):
    soluciones = leer_csv(ARCHIVO_SOLUCIONES)
    resultados = [s for s in soluciones if int(s["id_caso"]) == caso_id]
    return resultados


@router.patch("/soluciones/{solucion_id}/votar", summary="Votar una solución como útil")
def votar_solucion(solucion_id: int):
    datos = leer_csv(ARCHIVO_SOLUCIONES)
    for d in datos:
        if int(d["id"]) == solucion_id:
            votos_actuales = int(d.get("votos_utiles", 0))
            d["votos_utiles"] = votos_actuales + 1
            escribir_csv(ARCHIVO_SOLUCIONES, CAMPOS_SOLUCIONES, datos)
            return {"mensaje": "Voto registrado exitosamente", "solucion": d}

    raise HTTPException(status_code=404, detail="Solución no encontrada")