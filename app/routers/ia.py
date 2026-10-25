from fastapi import APIRouter
from pydantic import BaseModel
from typing import List

router = APIRouter(prefix="/ia", tags=["Aprendizaje Autónomo y Prevención"])

class AnalisisRequest(BaseModel):
    experiencia_usuario: str

class AnalisisResponse(BaseModel):
    etiquetas_detectadas: List[str]
    recomendacion_automatica: str
    fuente_sugerida: str

@router.post("/analizar-incidente", response_model=AnalisisResponse)
def analizar_incidente(request: AnalisisRequest):
    """
    Simula el modelo RAG. Lee la experiencia del usuario y genera un análisis automático.
    """
    texto = request.experiencia_usuario.lower()
    etiquetas = []
    recomendacion = "Mantén actualizados tus sistemas y cambia tus contraseñas regularmente."
    fuente = "Recomendación general del sistema"

    if "correo" in texto or "enlace" in texto or "banco" in texto:
        etiquetas.append("Phishing")
        etiquetas.append("Ingeniería Social")
        recomendacion = "Nunca hagas clic en enlaces de correos no solicitados. Verifica la URL y contacta a la entidad por canales oficiales."
        fuente = "Base de datos MITRE ATT&CK - Phishing"
    elif "bloqueado" in texto or "rescate" in texto or "criptomonedas" in texto:
        etiquetas.append("Ransomware")
        recomendacion = "Aísla el equipo de la red inmediatamente. No pagues el rescate y restaura desde tu última copia de seguridad aislada."
        fuente = "Guía de respuesta a incidentes NIST SP 800-61"

    if not etiquetas:
        etiquetas.append("Amenaza Genérica")

    return AnalisisResponse(
        etiquetas_detectadas=etiquetas,
        recomendacion_automatica=recomendacion,
        fuente_sugerida=fuente
    )