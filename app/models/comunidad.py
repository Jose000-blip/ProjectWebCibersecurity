from sqlmodel import SQLModel, Field
from typing import Optional
from datetime import datetime

class CasoUsuario(SQLModel, table=True):
    id: Optional[int] = Field(default=None, primary_key=True)
    usuario: str
    titulo: str
    experiencia: str
    # Para SQLite simple, guardamos las etiquetas como un string separado por comas
    etiquetas_ia: Optional[str] = Field(default="")
    fecha: datetime = Field(default_factory=datetime.utcnow)

class Solucion(SQLModel, table=True):
    id: Optional[int] = Field(default=None, primary_key=True)
    id_caso: int = Field(foreign_key="casousuario.id")
    usuario: str
    consejo_o_solucion: str