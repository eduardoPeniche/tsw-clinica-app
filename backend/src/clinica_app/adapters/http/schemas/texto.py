from typing import Annotated

from pydantic import Field

# Sin < ni >: la API no guarda HTML (alerta ZAP 40014).
TextoSinHtml = Annotated[str, Field(pattern=r"^[^<>]*$")]
