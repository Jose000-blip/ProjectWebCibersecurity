from datetime import datetime
from typing import Literal

from pydantic import BaseModel, ConfigDict, Field


class CasoUsuario(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int | None = None
    usuario: str = Field(min_length=2, max_length=80)
    titulo: str = Field(min_length=4, max_length=160)
    experiencia: str = Field(min_length=10, max_length=5000)
    etiquetas_ia: str = "Amenaza Genérica"
    severidad: Literal["Alta", "Media", "Baja"] = "Media"
    imagen_evidencia: str | None = None
    estado: Literal["Activo", "Inactivo"] = "Activo"
    fecha_creacion: datetime | None = None


class CasoCrear(BaseModel):
    usuario: str = Field(min_length=2, max_length=80)
    titulo: str = Field(min_length=4, max_length=160)
    experiencia: str = Field(min_length=10, max_length=5000)
    severidad: Literal["Alta", "Media", "Baja"] = "Media"


class Solucion(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int | None = None
    id_caso: int
    usuario: str = Field(min_length=2, max_length=80)
    consejo_o_solucion: str = Field(min_length=5, max_length=3000)
    votos_utiles: int = Field(default=0, ge=0)
    estado: Literal["Activo", "Inactivo"] = "Activo"
    fecha_creacion: datetime | None = None


class SolucionCrear(BaseModel):
    id_caso: int = Field(gt=0)
    usuario: str = Field(min_length=2, max_length=80)
    consejo_o_solucion: str = Field(min_length=5, max_length=3000)
