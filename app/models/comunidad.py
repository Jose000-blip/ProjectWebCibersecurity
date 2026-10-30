from pydantic import BaseModel, Field
from typing import Optional

class CasoUsuario(BaseModel):
    id: Optional[int] = Field(default=None, description="ID autogenerado")
    usuario: str = Field(..., examples=["Jose_Admin"])
    titulo: str = Field(..., examples=["Intento de fraude bancario"])
    experiencia: str = Field(..., examples=["Me llegó un correo de mi banco pidiendo validar mi cuenta."])
    etiquetas_ia: Optional[str] = Field(default="", description="Clasificación RAG")
    estado: str = Field(default="Activo", description="Permite borrado lógico (Activo/Inactivo)")

class Solucion(BaseModel):
    id: Optional[int] = Field(default=None)
    id_caso: int = Field(..., description="ID del caso al que se responde", examples=[1])
    usuario: str = Field(..., examples=["CyberExperto"])
    consejo_o_solucion: str = Field(..., examples=["No hagas clic. Repórtalo al banco y bloquea el remitente."])
    votos_utiles: int = Field(default=0, description="Cantidad de votos útiles de la comunidad")
    estado: str = Field(default="Activo", description="Permite borrado lógico (Activo/Inactivo)")
