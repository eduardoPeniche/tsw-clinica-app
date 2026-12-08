from datetime import date
from uuid import UUID

from pydantic import BaseModel

from clinica_app.adapters.http.schemas.texto import TextoSinHtml


class PacienteInput(BaseModel):
    nombre: TextoSinHtml
    fecha_nacimiento: date
    contacto: TextoSinHtml


class PacienteOutput(PacienteInput):
    # La salida no valida: los datos guardados antes se deben poder leer.
    nombre: str
    contacto: str
    id: UUID
