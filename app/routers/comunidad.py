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
def listar_casos(
        skip: int = 0,
        limit: int = 10,
        palabra_clave: str = None,
        session: Session = Depends(get_session)
):
    """
    Lista los casos. Permite paginación (skip/limit) y buscar por palabra clave en la experiencia.
    """
    from sqlmodel import select

    query = select(CasoUsuario)

    # Si el usuario escribe algo en el buscador de Swagger
    if palabra_clave:
        query = query.where(CasoUsuario.experiencia.contains(palabra_clave))

    # Paginación
    casos = session.exec(query.offset(skip).limit(limit)).all()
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

@router.delete("/casos/{caso_id}")
def eliminar_caso(caso_id: int, session: Session = Depends(get_session)):
    """Elimina un caso publicado."""
    caso = session.get(CasoUsuario, caso_id)
    if not caso:
        raise HTTPException(status_code=404, detail="Caso no encontrado.")
    session.delete(caso)
    session.commit()
    return {"mensaje": "Caso eliminado exitosamente"}

@router.put("/casos/{caso_id}", response_model=CasoUsuario)
def actualizar_caso(caso_id: int, titulo_nuevo: str, experiencia_nueva: str, session: Session = Depends(get_session)):
    """Actualiza la información de un caso existente."""
    caso = session.get(CasoUsuario, caso_id)
    if not caso:
        raise HTTPException(status_code=404, detail="Caso no encontrado.")

    caso.titulo = titulo_nuevo
    caso.experiencia = experiencia_nueva
    session.add(caso)
    session.commit()
    session.refresh(caso)
    return caso

@router.get("/casos/{caso_id}")
def obtener_caso_con_soluciones(caso_id: int, session: Session = Depends(get_session)):
    """Obtiene un caso específico y muestra todas las soluciones que la comunidad le ha dado."""
    caso = session.get(CasoUsuario, caso_id)
    if not caso:
        raise HTTPException(status_code=404, detail="Caso no encontrado")

    # Gracias a Relationship, 'caso.soluciones' ya tiene todas las respuestas
    return {
        "caso": caso,
        "soluciones_comunidad": caso.soluciones
    }