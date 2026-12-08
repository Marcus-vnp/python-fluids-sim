"""Propriedades e seleções ajustadas pelo painel durante a simulação."""

from dataclasses import dataclass

from default import (
    DENSIDADE_INICIAL, DENSIDADE_RELATIVA, DIFUSAO, INTENSIDADE_BASE,
    INTENSIDADE_CORANTE, INTENSIDADE_PRESSAO, MODO_INICIAL, RAIO_INICIAL,
)


@dataclass
class Parametros:
    campo: str = "rotacao"
    intensidade: float = INTENSIDADE_BASE
    nu: float = 0.0
    D: float = DIFUSAO
    rho: float = DENSIDADE_RELATIVA
    pressao: float = INTENSIDADE_PRESSAO
    corante: float = INTENSIDADE_CORANTE
    raio: int = RAIO_INICIAL
    modo_mouse: str = "pontos"
    exibicao: str = MODO_INICIAL
    densidade: int = DENSIDADE_INICIAL
    escala: str = "auto"
