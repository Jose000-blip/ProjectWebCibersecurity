from pydantic import BaseModel
from typing import Optional

class CasoUsuario(BaseModel):
    id: Optional[int] = None
    usuario: str
    titulo: str
    experiencia: str
    etiquetas_ia: Optional[str] = ""

class Solucion(BaseModel):
    id: Optional[int] = None
    id_caso: int
    usuario: str
    consejo_o_solucion: str