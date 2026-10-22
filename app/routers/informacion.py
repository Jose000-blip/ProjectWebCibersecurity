from fastapi import APIRouter, Depends, HTTPException
from sqlmodel import Session, select
from typing import List
from app.database import get_session
from app.models.informacion import InfoItem

router = APIRouter(prefix="/informacion", tags=["Módulo Informativo"])

@router.get("/{categoria}", response_model=List[InfoItem])
def obtener_informacion(categoria: str, session: Session = Depends(get_session)):
    statement = select(InfoItem).where(InfoItem.categoria == categoria.lower())
    resultados = session.exec(statement).all()
    if not resultados:
        raise HTTPException(status_code=404, detail="Categoría sin datos o no encontrada.")
    return resultados

@router.post("/", response_model=InfoItem)
def crear_informacion(item: InfoItem, session: Session = Depends(get_session)):
    """Endpoint temporal para llenar la base de datos desde Swagger"""
    session.add(item)
    session.commit()
    session.refresh(item)
    return item