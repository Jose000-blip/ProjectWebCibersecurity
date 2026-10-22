from fastapi import APIRouter, Depends, HTTPException
from sqlmodel import Session, select
from typing import List
from app.database import get_session
from app.models.comunidad import CasoUsuario, Solucion

router = APIRouter(prefix="/comunidad", tags=["Comunidad"])


@router.post("/casos", response_model=CasoUsuario)
def publicar_experiencia(caso: CasoUsuario, session: Session = Depends(get_session)):
    # Simulación de IA básica
    etiquetas = []
    if "correo" in caso.experiencia.lower():
        etiquetas.append("Phishing")

    caso.etiquetas_ia = ",".join(etiquetas)

    session.add(caso)
    session.commit()
    session.refresh(caso)
    return caso


@router.get("/casos", response_model=List[CasoUsuario])
def listar_casos(session: Session = Depends(get_session)):
    casos = session.exec(select(CasoUsuario)).all()
    return casos


@router.post("/soluciones", response_model=Solucion)
def aportar_solucion(solucion: Solucion, session: Session = Depends(get_session)):
    # Verificar que el caso existe
    caso = session.get(CasoUsuario, solucion.id_caso)
    if not caso:
        raise HTTPException(status_code=404, detail="El caso no existe.")

    session.add(solucion)
    session.commit()
    session.refresh(solucion)
    return solucion
