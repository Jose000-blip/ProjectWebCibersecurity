from fastapi import APIRouter, Depends, HTTPException, Request
from fastapi.responses import RedirectResponse
from pydantic import ValidationError
from sqlalchemy import select
from sqlalchemy.orm import Session

from app.database import get_db
from app.models.entities import InfoItemDB
from app.models.informacion import InfoItem
from app.web import templates, wants_html

router = APIRouter(prefix="/informacion", tags=["Módulo Informativo"])
VALID_CATEGORIES = {"ataques", "defensas", "herramientas"}



@router.post("/", response_model=InfoItem)
async def crear_informacion(request: Request, db: Session = Depends(get_db)):
    if "application/json" in request.headers.get("content-type", ""):
        try:
            data = await request.json()
        except ValueError as exc:
            raise HTTPException(status_code=400, detail="El cuerpo JSON no es válido.") from exc
    else:
        data = dict(await request.form())
    try:
        item = InfoItem.model_validate(data)
    except ValidationError as exc:
        raise HTTPException(status_code=422, detail=exc.errors()) from exc
    registro = InfoItemDB(**item.model_dump(exclude={"id"}))
    db.add(registro)
    db.commit()
    db.refresh(registro)
    if wants_html(request):
        return RedirectResponse("/informacion/", status_code=303)
    return registro


@router.get("/", response_model=list[InfoItem])
@router.get("/{categoria}", response_model=list[InfoItem])
def obtener_informacion(
    request: Request,
    categoria: str | None = None,
    db: Session = Depends(get_db),
):
    query = select(InfoItemDB)
    if categoria:
        if categoria.lower() not in VALID_CATEGORIES:
            raise HTTPException(status_code=404, detail="Categoría sin datos o no encontrada.")
        query = query.where(InfoItemDB.categoria == categoria.lower())
    resultados = db.scalars(query.order_by(InfoItemDB.id)).all()
    if categoria and not resultados:
        raise HTTPException(status_code=404, detail="Categoría sin datos o no encontrada.")
    if wants_html(request):
        return templates.TemplateResponse(
            request=request, name="informacion.html",
            context={"items": resultados, "categoria": categoria or ""},
        )
    return resultados


@router.delete("/{item_id}", summary="Eliminar información (borrado físico)")
def eliminar_informacion(item_id: int, db: Session = Depends(get_db)):
    item = db.get(InfoItemDB, item_id)
    if not item:
        raise HTTPException(status_code=404, detail="Elemento informativo no encontrado")
    db.delete(item)
    db.commit()
    return {"mensaje": f"Elemento {item_id} eliminado exitosamente."}
