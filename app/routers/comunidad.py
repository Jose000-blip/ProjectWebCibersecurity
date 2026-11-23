import uuid
from pathlib import Path

from fastapi import APIRouter, Depends, HTTPException, Query, Request, UploadFile
from fastapi.responses import RedirectResponse
from pydantic import ValidationError
from sqlalchemy import or_, select
from sqlalchemy.orm import Session, selectinload
from starlette.datastructures import UploadFile as StarletteUploadFile

from app.database import get_db
from app.models.comunidad import CasoCrear, CasoUsuario, Solucion, SolucionCrear
from app.models.entities import CasoUsuarioDB, SolucionDB
from app.web import templates, wants_html

router = APIRouter(prefix="/comunidad", tags=["Comunidad y Participación"])
UPLOAD_DIR = Path(__file__).resolve().parents[1] / "static" / "uploads"
MAX_IMAGE_SIZE = 5 * 1024 * 1024
ALLOWED_IMAGES = {
    "image/jpeg": (".jpg", ".jpeg", {b"\xff\xd8\xff"}),
    "image/png": (".png", {b"\x89PNG\r\n\x1a\n"}),
    "image/gif": (".gif", {b"GIF87a", b"GIF89a"}),
    "image/webp": (".webp", {b"RIFF"}),
}


async def _payload(request: Request) -> tuple[dict, UploadFile | None]:
    if "application/json" in request.headers.get("content-type", ""):
        try:
            return await request.json(), None
        except ValueError as exc:
            raise HTTPException(status_code=400, detail="El cuerpo JSON no es válido.") from exc
    form = await request.form()
    upload = form.get("imagen_evidencia")
    data = dict(form)
    if isinstance(upload, StarletteUploadFile):
        data.pop("imagen_evidencia", None)
        return data, upload
    return data, None


async def _save_image(upload: UploadFile | None) -> str | None:
    if upload is None or not upload.filename:
        return None
    content_type = upload.content_type or ""
    allowed_extensions, signatures = ALLOWED_IMAGES.get(content_type, ((), set()))
    extension = Path(upload.filename).suffix.casefold()
    if not allowed_extensions or extension not in allowed_extensions:
        raise HTTPException(status_code=422, detail="Formato de imagen no permitido.")
    content = await upload.read(MAX_IMAGE_SIZE + 1)
    if len(content) > MAX_IMAGE_SIZE:
        raise HTTPException(status_code=422, detail="La imagen supera el límite de 5 MB.")
    if not any(content.startswith(signature) for signature in signatures):
        raise HTTPException(status_code=422, detail="El contenido no coincide con una imagen válida.")
    suffix = ".jpg" if content_type == "image/jpeg" else extension
    UPLOAD_DIR.mkdir(parents=True, exist_ok=True)
    filename = f"{uuid.uuid4().hex}{suffix}"
    (UPLOAD_DIR / filename).write_bytes(content)
    return f"/static/uploads/{filename}"


def _clasificar(texto: str) -> str:
    texto = texto.casefold()
    etiquetas = []
    if any(term in texto for term in ("correo", "enlace", "phishing", "suplantación", "suplantacion")):
        etiquetas.append("Phishing")
    if any(term in texto for term in ("tarjeta", "banco", "transferencia", "fraude")):
        etiquetas.append("Fraude Financiero")
    if any(term in texto for term in ("ransomware", "rescate", "cifrado", "malware", "troyano", "virus")):
        etiquetas.append("Malware / Ransomware")
    if any(term in texto for term in ("ingeniería social", "ingenieria social", "llamada", "urgencia", "soporte técnico", "soporte tecnico")):
        etiquetas.append("Ingeniería Social")
    return ", ".join(dict.fromkeys(etiquetas)) if etiquetas else "Amenaza Genérica"


def _severidad(etiquetas: str, indicada: str) -> str:
    if "Ransomware" in etiquetas or "Fraude Financiero" in etiquetas:
        return "Alta"
    return indicada


@router.post("/casos", response_model=CasoUsuario, summary="Publicar un nuevo caso")
async def publicar_experiencia(request: Request, db: Session = Depends(get_db)):
    raw, upload = await _payload(request)
    try:
        payload = CasoCrear.model_validate(raw)
    except ValidationError as exc:
        raise HTTPException(status_code=422, detail=exc.errors()) from exc
    etiquetas = _clasificar(f"{payload.titulo} {payload.experiencia}")
    imagen = await _save_image(upload)
    case_data = payload.model_dump()
    case_data.update(
        etiquetas_ia=etiquetas,
        severidad=_severidad(etiquetas, payload.severidad),
        imagen_evidencia=imagen,
    )
    caso = CasoUsuarioDB(**case_data)
    db.add(caso)
    db.commit()
    db.refresh(caso)
    if wants_html(request):
        return RedirectResponse("/comunidad", status_code=303)
    return caso


@router.get("/casos", response_model=list[CasoUsuario], summary="Listar y buscar casos")
def listar_casos(
    request: Request,
    palabra_clave: str | None = Query(None, description="Filtrar por palabra"),
    categoria: str | None = Query(None),
    estado: str = Query("Activo", pattern="^(Activo|Inactivo)$"),
    historico: bool = Query(False),
    skip: int = Query(0, ge=0),
    limit: int = Query(10, ge=1, le=50),
    db: Session = Depends(get_db),
):
    estado_consulta = "Inactivo" if historico else estado
    query = select(CasoUsuarioDB).where(CasoUsuarioDB.estado == estado_consulta)
    if palabra_clave:
        pattern = f"%{palabra_clave}%"
        query = query.where(or_(CasoUsuarioDB.titulo.ilike(pattern), CasoUsuarioDB.experiencia.ilike(pattern)))
    if categoria:
        query = query.where(CasoUsuarioDB.etiquetas_ia.ilike(f"%{categoria}%"))
    casos = db.scalars(query.order_by(CasoUsuarioDB.id).offset(skip).limit(limit)).all()
    if wants_html(request):
        return templates.TemplateResponse(
            request=request,
            name="comunidad.html",
            context={"casos": casos, "historico": estado_consulta == "Inactivo", "filtros": {
                "palabra_clave": palabra_clave or "", "categoria": categoria or "", "estado": estado_consulta
            }},
        )
    return casos


@router.get("/casos/{caso_id}", response_model=CasoUsuario, summary="Consultar un caso")
def obtener_caso(caso_id: int, request: Request, db: Session = Depends(get_db)):
    caso = db.scalar(
        select(CasoUsuarioDB)
        .options(selectinload(CasoUsuarioDB.soluciones))
        .where(CasoUsuarioDB.id == caso_id)
    )
    if caso is None:
        raise HTTPException(status_code=404, detail="Caso no encontrado")
    if caso.estado != "Activo" and not wants_html(request):
        raise HTTPException(status_code=404, detail="Caso no encontrado")
    if wants_html(request):
        return templates.TemplateResponse(
            request=request, name="caso_detalle.html",
            context={"caso": caso, "soluciones": [s for s in caso.soluciones if s.estado == "Activo"]},
        )
    return caso


@router.delete("/casos/{caso_id}", summary="Desactivar un caso (borrado lógico)")
def eliminar_caso(caso_id: int, db: Session = Depends(get_db)):
    caso = db.get(CasoUsuarioDB, caso_id)
    if not caso:
        raise HTTPException(status_code=404, detail="Caso no encontrado")
    caso.estado = "Inactivo"
    db.commit()
    return {"mensaje": f"Caso {caso_id} desactivado (mantenido en histórico)."}


@router.post("/soluciones", response_model=Solucion, summary="Aportar una solución")
async def aportar_solucion(request: Request, db: Session = Depends(get_db)):
    raw, _ = await _payload(request)
    try:
        payload = SolucionCrear.model_validate(raw)
    except ValidationError as exc:
        raise HTTPException(status_code=422, detail=exc.errors()) from exc
    caso = db.get(CasoUsuarioDB, payload.id_caso)
    if not caso or caso.estado != "Activo":
        raise HTTPException(status_code=404, detail="El caso especificado no existe o está inactivo.")
    solucion = SolucionDB(**payload.model_dump())
    db.add(solucion)
    db.commit()
    db.refresh(solucion)
    if wants_html(request):
        return RedirectResponse(f"/comunidad/casos/{caso.id}", status_code=303)
    return solucion


@router.get("/casos/{caso_id}/soluciones", response_model=list[Solucion])
def ver_soluciones(caso_id: int, db: Session = Depends(get_db)):
    if not db.get(CasoUsuarioDB, caso_id):
        raise HTTPException(status_code=404, detail="Caso no encontrado")
    return db.scalars(
        select(SolucionDB).where(
            SolucionDB.id_caso == caso_id, SolucionDB.estado == "Activo"
        ).order_by(SolucionDB.id)
    ).all()


@router.patch("/soluciones/{solucion_id}/votar")
def votar_solucion(solucion_id: int, db: Session = Depends(get_db)):
    solucion = db.get(SolucionDB, solucion_id)
    if not solucion or solucion.estado != "Activo":
        raise HTTPException(status_code=404, detail="Solución no encontrada")
    solucion.votos_utiles += 1
    db.commit()
    db.refresh(solucion)
    return {"mensaje": "Voto registrado exitosamente", "solucion": solucion}


@router.delete("/soluciones/{solucion_id}", summary="Desactivar solución (borrado lógico)")
def eliminar_solucion(solucion_id: int, db: Session = Depends(get_db)):
    solucion = db.get(SolucionDB, solucion_id)
    if not solucion:
        raise HTTPException(status_code=404, detail="Solución no encontrada")
    solucion.estado = "Inactivo"
    db.commit()
    return {"mensaje": f"Solución {solucion_id} desactivada (mantenida en histórico)."}
