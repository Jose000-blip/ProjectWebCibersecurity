from sqlmodel import SQLModel, Field
from typing import Optional

class InfoItem(SQLModel, table=True):
    id: Optional[int] = Field(default=None, primary_key=True)
    titulo: str
    descripcion: str
    categoria: str  # ataques, defensas, herramientas, auditorias, estafas