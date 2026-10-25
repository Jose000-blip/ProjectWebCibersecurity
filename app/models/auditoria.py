from sqlmodel import SQLModel, Field
from typing import Optional

class Auditoria(SQLModel, table=True):
    id: Optional[int] = Field(default=None, primary_key=True)
    normativa: str
    descripcion: str
    pasos_clave: str