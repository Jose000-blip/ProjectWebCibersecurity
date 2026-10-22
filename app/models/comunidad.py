from sqlmodel import SQLModel, Field, Relationship
from typing import Optional, List
from datetime import datetime

class Solucion(SQLModel, table=True):
    id: Optional[int] = Field(default=None, primary_key=True)
    id_caso: Optional[int] = Field(default=None, foreign_key="casousuario.id")
    usuario: str
    consejo_o_solucion: str

    # Relación hacia el caso
    caso: Optional["CasoUsuario"] = Relationship(back_populates="soluciones")

class CasoUsuario(SQLModel, table=True):
    id: Optional[int] = Field(default=None, primary_key=True)
    usuario: str
    titulo: str
    experiencia: str
    etiquetas_ia: Optional[str] = Field(default="")
    fecha: datetime = Field(default_factory=datetime.utcnow)

    # Relación hacia las soluciones (Una lista de soluciones)
    soluciones: List[Solucion] = Relationship(back_populates="caso")