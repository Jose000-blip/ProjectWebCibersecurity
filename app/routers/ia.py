from typing import List, Literal

from fastapi import APIRouter, HTTPException, Request
from pydantic import BaseModel, Field, ValidationError

from app.web import templates, wants_html

router = APIRouter(prefix="/ia", tags=["Aprendizaje Autónomo y Prevención"])


class AnalisisRequest(BaseModel):
    experiencia_usuario: str = Field(min_length=10, max_length=5000)


class AnalisisResponse(BaseModel):
    etiquetas_detectadas: List[str]
    severidad: Literal["Alta", "Media", "Baja"]
    recomendacion_automatica: str
    fuente_sugerida: str
    tecnicas_mitre: list[str]
    marco_nist: str


def clasificar_incidente(texto: str) -> AnalisisResponse:
    texto = texto.casefold()
    etiquetas: list[str] = []
    recomendaciones: list[str] = []
    tecnicas: list[str] = []
    if any(term in texto for term in ("correo", "enlace", "phishing", "adjunto", "suplantación", "suplantacion")):
        etiquetas.append("Phishing")
        recomendaciones.append(
            "No abras enlaces ni adjuntos; verifica la solicitud por un canal oficial, reporta el mensaje "
            "y restablece credenciales si fueron expuestas."
        )
        tecnicas.append("MITRE ATT&CK T1566 - Phishing")
    if any(term in texto for term in ("tarjeta", "banco", "transferencia", "fraude")):
        etiquetas.append("Fraude Financiero")
        recomendaciones.append(
            "Contacta inmediatamente a la entidad financiera usando su canal oficial, bloquea el medio "
            "de pago y conserva comprobantes y comunicaciones."
        )
        tecnicas.append("MITRE ATT&CK T1598 - Phishing for Information")
    if any(term in texto for term in ("ransomware", "rescate", "cifrado", "malware", "troyano", "virus")):
        etiquetas.append("Malware / Ransomware")
        recomendaciones.append(
            "Aísla el dispositivo de la red, no pagues ni alteres evidencias y activa respuesta a incidentes; "
            "restaura únicamente desde copias verificadas y desconectadas."
        )
        tecnicas.append("MITRE ATT&CK T1486 - Data Encrypted for Impact")
    if any(term in texto for term in ("ingeniería social", "ingenieria social", "llamada", "urgencia", "soporte técnico")):
        etiquetas.append("Ingeniería Social")
        recomendaciones.append(
            "Finaliza la interacción, verifica la identidad mediante un canal independiente y reporta el intento."
        )
        tecnicas.append("MITRE ATT&CK T1566 - Phishing (social engineering)")
    if not etiquetas:
        etiquetas.append("Amenaza Genérica")
        recomendaciones.append(
            "Registra hora, origen y síntomas; evita interactuar con contenido sospechoso y escala el caso "
            "al equipo de seguridad para triage."
        )
        tecnicas.append("MITRE ATT&CK: requiere más indicadores para mapear una técnica")
    severidad = "Alta" if any(
        etiqueta in etiquetas for etiqueta in ("Malware / Ransomware", "Fraude Financiero")
    ) else "Media" if etiquetas != ["Amenaza Genérica"] else "Baja"
    return AnalisisResponse(
        etiquetas_detectadas=etiquetas,
        severidad=severidad,
        recomendacion_automatica=" ".join(recomendaciones),
        fuente_sugerida="MITRE ATT&CK v15; NIST CSF 2.0; NIST SP 800-61 Rev. 2",
        tecnicas_mitre=tecnicas,
        marco_nist=(
            "NIST CSF 2.0: Govern, Identify, Protect, Detect, Respond y Recover. "
            "NIST SP 800-61 Rev. 2: preparación, detección y análisis, contención, erradicación y recuperación."
        ),
    )


@router.post("/analizar-incidente", response_model=AnalisisResponse)
async def analizar_incidente(request: Request):
    if "application/json" in request.headers.get("content-type", ""):
        try:
            data = await request.json()
        except ValueError as exc:
            raise HTTPException(status_code=400, detail="El cuerpo JSON no es válido.") from exc
    else:
        data = dict(await request.form())
    try:
        payload = AnalisisRequest.model_validate(data)
    except ValidationError as exc:
        raise HTTPException(status_code=422, detail=exc.errors()) from exc
    resultado = clasificar_incidente(payload.experiencia_usuario)
    if wants_html(request):
        return templates.TemplateResponse(
            request=request, name="ia.html", context={"resultado": resultado, "texto": payload.experiencia_usuario}
        )
    return resultado
