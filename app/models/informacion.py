from pydantic import BaseModel
from typing import Optional

class InfoItem(BaseModel):
    id: Optional[int] = None
    titulo: str
    descripcion: str
    categoria: str