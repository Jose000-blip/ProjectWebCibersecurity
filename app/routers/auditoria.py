from fastapi import APIRouter, Depends, HTTPException
from sqlmodel import Session, select
from typing import List
from app.database import get_session
from app.models.auditoria import Auditoria

router = APIRouter(prefix="/auditorias", tags=["Auditorías y Cumplimiento"])

@router.post("/", response_model=Auditoria)
def crear_auditoria(auditoria: Auditoria, session: Session = Depends(get_session)):
    """Añade una nueva normativa o estándar de ciberseguridad."""
    session.add(auditoria)
    session.commit()
    session.refresh(auditoria)
    return auditoria

@router.get("/", response_model=List[Auditoria])
def listar_auditorias(session: Session = Depends(get_session)):
    """Consulta todas las guías de auditoría disponibles en la plataforma."""
    return session.exec(select(Auditoria)).all()