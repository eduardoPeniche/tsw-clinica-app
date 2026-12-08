from clinica_app.domain.exceptions import ValidacionDominioError

CARACTERES_PROHIBIDOS = frozenset("<>")


def validar_sin_marcado(valor: str, campo: str) -> None:
    if not CARACTERES_PROHIBIDOS.isdisjoint(valor):
        raise ValidacionDominioError(f"{campo} no puede contener '<' ni '>'.")
