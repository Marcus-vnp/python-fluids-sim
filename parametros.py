"""Propriedades do fluido que o menu altera em tempo de execução (fonte única da verdade)."""

from dataclasses import dataclass

from default import DIFUSAO, GAMA_INICIAL, INTENSIDADE_BASE_INICIAL, NUCLEO_INICIAL, VISCOSIDADE_INICIAL


@dataclass
class Parametros:
    campo: str = "rotacao"                       # 'rotacao', 'horizontal' ou 'nenhum'
    intensidade: float = INTENSIDADE_BASE_INICIAL
    gama: float = GAMA_INICIAL                   # circulação de cada vórtice novo
    nucleo: float = NUCLEO_INICIAL               # núcleo inicial de cada vórtice novo
    nu: float = VISCOSIDADE_INICIAL              # espalhamento viscoso dos vórtices
    D: float = DIFUSAO                           # difusão do corante
    decaimento: float = 0.0                      # perda de corante por segundo simulado
    empuxo: float = 0.0                          # > 0 sobe, < 0 afunda
