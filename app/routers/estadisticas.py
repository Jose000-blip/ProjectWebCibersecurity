from collections import Counter

from fastapi import APIRouter, Depends, Request
from sqlalchemy import func, select
from sqlalchemy.orm import Session

from app.database import get_db
from app.models.entities import CasoUsuarioDB, DatasetAmenazaDB, InfoItemDB, SolucionDB
from app.web import templates, wants_html

router = APIRouter(prefix="/estadisticas", tags=["Métricas del Sistema"])


def coincide_vector(caso: CasoUsuarioDB, tipo_amenaza: str) -> bool:
    labels = caso.etiquetas_ia.casefold()
    threat = tipo_amenaza.casefold()
    if "malware / ransomware" in labels and threat in {"malware", "ransomware"}:
        narrative = f"{caso.titulo} {caso.experiencia}".casefold()
        ransomware_terms = ("ransomware", "rescate", "cifrado", "cifró", "cifrada")
        is_ransomware = any(term in narrative for term in ransomware_terms)
        return is_ransomware if threat == "ransomware" else not is_ransomware
    return threat in labels


def construir_metricas(db: Session) -> dict:
    casos = db.scalars(select(CasoUsuarioDB)).all()
    soluciones_activas = db.scalars(
        select(SolucionDB).where(SolucionDB.estado == "Activo")
    ).all()
    amenazas = [c.etiquetas_ia for c in casos if c.etiquetas_ia]
    top = Counter(
        etiqueta.strip()
        for etiquetas in amenazas
        for etiqueta in etiquetas.split(",")
        if etiqueta.strip() != "Amenaza Genérica"
    )
    dataset = db.scalars(select(DatasetAmenazaDB)).all()
    matched = [
        caso for caso in casos
        if any(coincide_vector(caso, row.tipo_amenaza) for row in dataset)
    ]
    latest_reference = {}
    for row in sorted(dataset, key=lambda item: item.anio):
        latest_reference[row.tipo_amenaza.casefold()] = row
    latest_total = sum(row.incidentes_reportados for row in latest_reference.values())
    vector_rows = []
    for threat, reference in sorted(latest_reference.items()):
        local_count = sum(coincide_vector(case, reference.tipo_amenaza) for case in casos)
        vector_rows.append(
            {
                "tipo_amenaza": reference.tipo_amenaza,
                "anio_referencia": reference.anio,
                "reportes_locales": local_count,
                "porcentaje_reportes_locales": round(100 * local_count / len(casos), 1) if casos else 0,
                "incidentes_historicos": reference.incidentes_reportados,
                "participacion_historica_pct": round(
                    100 * reference.incidentes_reportados / latest_total, 1
                ) if latest_total else 0,
                "costo_promedio_usd": reference.costo_promedio_usd,
                "impacto_estimado_usd": round(local_count * reference.costo_promedio_usd, 2),
                "fuente": reference.fuente,
            }
        )
    estimated_impact = sum(
        reference.costo_promedio_usd
        for caso in matched
        for threat, reference in latest_reference.items()
        if coincide_vector(caso, threat)
    )
    return {
        "resumen_general": {
            "total_casos_reportados": len(casos),
            "casos_activos": sum(c.estado == "Activo" for c in casos),
            "casos_historicos_inactivos": sum(c.estado == "Inactivo" for c in casos),
            "total_soluciones_comunidad": len(soluciones_activas),
            "articulos_informativos": db.scalar(select(func.count()).select_from(InfoItemDB)) or 0,
        },
        "top_amenazas_detectadas": dict(top.most_common(5)),
        "soluciones_mas_votadas": [
            {"id": s.id, "consejo_o_solucion": s.consejo_o_solucion, "votos_utiles": s.votos_utiles}
            for s in sorted(soluciones_activas, key=lambda row: row.votos_utiles, reverse=True)[:5]
        ],
        "contraste_dataset": {
            "reportes_coincidentes": len(matched),
            "porcentaje_coincidencia": round(100 * len(matched) / len(casos), 1) if casos else 0,
            "impacto_estimado_usd": round(estimated_impact, 2),
            "comparativo_vectores": vector_rows,
            "dataset": [
                {
                    "anio": row.anio,
                    "tipo_amenaza": row.tipo_amenaza,
                    "sector_afectado": row.sector_afectado,
                    "incidentes_reportados": row.incidentes_reportados,
                    "costo_promedio_usd": row.costo_promedio_usd,
                    "fuente": row.fuente,
                }
                for row in dataset
            ],
        },
        "salud_plataforma": "Excelente",
    }


@router.get("/", summary="Métricas y contraste con dataset")
def obtener_metricas(request: Request, db: Session = Depends(get_db)):
    metricas = construir_metricas(db)
    if wants_html(request):
        return templates.TemplateResponse(
            request=request, name="dashboard.html", context={"metricas": metricas}
        )
    return metricas
