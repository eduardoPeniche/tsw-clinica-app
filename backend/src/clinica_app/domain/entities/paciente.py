from dataclasses import dataclass, field
from datetime import UTC, date, datetime
from uuid import UUID, uuid4

from clinica_app.domain.exceptions import ValidacionDominioError
from clinica_app.domain.validaciones import validar_sin_marcado


@dataclass
class Paciente:
    nombre: str
    fecha_nacimiento: date
    contacto: str
    id: UUID = field(default_factory=uuid4)

    def __post_init__(self) -> None:
        if not self.nombre.strip():
            raise ValidacionDominioError("El nombre del paciente es obligatorio.")
        if self.fecha_nacimiento > datetime.now(UTC).date():
            raise ValidacionDominioError(
                "La fecha de nacimiento no puede estar en el futuro."
            )
        if not self.contacto.strip():
            raise ValidacionDominioError("El contacto del paciente es obligatorio.")
        validar_sin_marcado(self.nombre, "El nombre del paciente")
        validar_sin_marcado(self.contacto, "El contacto del paciente")
