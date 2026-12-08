from uuid import UUID

from pydantic import BaseModel

from clinica_app.adapters.http.schemas.texto import TextoSinHtml


class MedicoInput(BaseModel):
    nombre: TextoSinHtml
    especialidad: TextoSinHtml


class MedicoOutput(MedicoInput):
    # La salida no valida: los datos guardados antes se deben poder leer.
    nombre: str
    especialidad: str
    id: UUID
