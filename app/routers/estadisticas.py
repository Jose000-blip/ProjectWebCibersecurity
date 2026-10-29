from fastapi import APIRouter
from app.database import leer_csv
from collections import Counter

router = APIRouter(prefix="/estadisticas", tags=["Métricas del Sistema"])


@router.get("/", summary="Obtener métricas globales de la plataforma")
def obtener_metricas():
    """Lee todos los archivos CSV y devuelve un panel de estadísticas en tiempo real."""
    casos = leer_csv("casos.csv")
    soluciones = leer_csv("soluciones.csv")
    info = leer_csv("informacion.csv")

    # Contar qué etiquetas de IA (ej. Phishing) son las más comunes
    etiquetas = []
    for caso in casos:
        if caso.get("etiquetas_ia") and caso["etiquetas_ia"] != "Amenaza Genérica":
            etiquetas.extend([e.strip() for e in caso["etiquetas_ia"].split(",")])

    top_amenazas = dict(Counter(etiquetas).most_common(3))

    return {
        "resumen_general": {
            "total_casos_reportados": len(casos),
            "total_soluciones_comunidad": len(soluciones),
            "articulos_informativos": len(info)
        },
        "top_amenazas_detectadas": top_amenazas,
        "salud_plataforma": "Excelente"
    }