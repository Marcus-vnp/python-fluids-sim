"""Trajetória do cursor e aceleração localizada sobre a grade física."""

from math import ceil, exp, expm1

import numpy as np

from calcs import pixel_para_fisico
from default import (
    ACELERACAO_MAXIMA, AMORTECIMENTO, CONCENTRACAO_FONTE_MAXIMA, Dx, Dy, GANHO_MOUSE, LARGURA_SIM,
    INTERVALO_REAL_MAXIMO, MAX_AMOSTRAS, MAX_SEGMENTOS, PASSO_RAIO, PERTURBACAO_MAXIMA,
    DECAIMENTO_PRESSAO, FATOR_SIGMA_RADIAL, IMPULSO_RADIAL_INICIAL,
    INTENSIDADE_REPULSAO, MAX_IMPULSOS_RADIAIS,
    PRESSAO_MAXIMA, RAIO_INICIAL, RAIO_MAXIMO, RAIO_MINIMO, TAMANHO_CELULA_X,
    FORCA_PRESSAO, TAMANHO_CELULA_Y, VERTICAL,
)


class Arraste:
    def __init__(self):
        self.raio = RAIO_INICIAL
        self.cursor = None
        self.anterior = None
        self.segmentos = []

    def apontar(self, pos):
        x, y = pos
        self.cursor = pos if 0 <= x < LARGURA_SIM and 0 <= y < VERTICAL else None
        if self.cursor is None:
            self.soltar()

    def pressionar(self, pos):
        self.apontar(pos)
        self.anterior = self.cursor

    def mover(self, pos, pressionado):
        self.apontar(pos)
        if not pressionado:
            self.soltar()
        if self.anterior is None:
            return
        if pos != self.anterior and len(self.segmentos) < MAX_SEGMENTOS:
            self.segmentos.append((self.anterior, pos))
        self.anterior = pos

    def soltar(self):
        self.anterior = None

    def cancelar(self):
        self.soltar()
        self.segmentos.clear()

    def ajustar_raio(self, passos):
        self.raio = min(RAIO_MAXIMO, max(RAIO_MINIMO, self.raio + passos * PASSO_RAIO))


def _janela_gaussiana(centro, raio):
    x, y = centro
    rx = raio * Dx / TAMANHO_CELULA_X
    ry = raio * Dy / TAMANHO_CELULA_Y
    janela = np.s_[max(0, ceil((x-rx)/Dx)):int((x+rx)/Dx)+1,
                   max(0, ceil((y-ry)/Dy)):int((y+ry)/Dy)+1]
    return janela, rx, ry


def somar_gaussiana(ax, ay, X, Y, centro, raio, forca):
    """Acumula só no retângulo que contém o disco, recortado pelo domínio."""
    x, y = centro
    janela, rx, ry = _janela_gaussiana(centro, raio)
    q2 = ((X[janela] - x) / rx)**2 + ((Y[janela] - y) / ry)**2
    # Gaussiana de sigma = raio/3, deslocada para chegar a zero no corte.
    cauda = exp(-4.5)
    peso = np.maximum(np.exp(-4.5 * q2) - cauda, 0.0) / (1 - cauda)
    ax[janela] += forca[0] * peso
    ay[janela] += forca[1] * peso


def _amostrar_trajetoria(segmentos, raio):
    """Pontos médios ao longo do arco, com custo limitado por frame."""
    inicios, fins = np.asarray(segmentos, dtype=float).transpose(1, 0, 2)
    deltas = fins - inicios
    comprimentos = np.hypot(deltas[:, 0], deltas[:, 1])
    acumulado = np.cumsum(comprimentos)
    distancia = acumulado[-1]
    if not np.isfinite(distancia) or distancia <= 0:
        return None

    # Pontos médios equidistantes no arco, sem privilegiar eventos mais densos.
    n = min(MAX_AMOSTRAS, max(1, ceil(distancia / (raio / 6))))
    arcos = (np.arange(n) + 0.5) * (distancia / n)
    indices = np.searchsorted(acumulado, arcos)
    fracao = 1 - (acumulado[indices] - arcos) / comprimentos[indices]
    pontos = inicios[indices] + fracao[:, None] * deltas[indices]

    return pontos, deltas[indices] / comprimentos[indices, None], distancia


def aceleracao_trajetoria(segmentos, raio, dt_real, X, Y, ax, ay):
    """Média espacial do gesto no frame. Retorna a última aceleração da seta."""
    ax.fill(0)
    ay.fill(0)
    if not segmentos or not 0 < dt_real <= INTERVALO_REAL_MAXIMO:
        return (0.0, 0.0)
    amostras = _amostrar_trajetoria(segmentos, raio)
    if amostras is None:
        return (0.0, 0.0)
    pontos, direcoes, distancia = amostras
    # Velocidade média em pixels/s real, com a direção local de cada segmento.
    direcoes *= (Dx / TAMANHO_CELULA_X, -Dy / TAMANHO_CELULA_Y)
    impulsos = direcoes * (GANHO_MOUSE * distancia)
    # Limitar antes da divisão evita overflow mesmo para dt_real muito pequeno.
    tempo_minimo = np.hypot(impulsos[:, 0], impulsos[:, 1]) / ACELERACAO_MAXIMA
    aceleracoes = impulsos / np.maximum(dt_real, tempo_minimo)[:, None]
    for ponto, aceleracao in zip(pontos, aceleracoes):
        somar_gaussiana(ax, ay, X, Y, pixel_para_fisico(*ponto), raio, aceleracao / len(pontos))
    return tuple(aceleracoes[-1])


def integrar_perturbacao(u, v, ax, ay, dt):
    """Solução de p' = a - lambda*p para aceleração constante no frame."""
    decaimento = exp(-AMORTECIMENTO * dt)
    ganho = -expm1(-AMORTECIMENTO * dt) / AMORTECIMENTO if AMORTECIMENTO else dt
    u *= decaimento
    v *= decaimento
    u += ganho * ax
    v += ganho * ay
    limitar_norma(u, v, PERTURBACAO_MAXIMA)


def limitar_norma(u, v, limite):
    divisor = np.maximum(1.0, np.hypot(u, v) / limite)
    u /= divisor
    v /= divisor


def somar_repulsao(ax, ay, X, Y, centro, raio, intensidade):
    """Acumula aceleração (ou impulso) radial com alcance circular em pixels."""
    janela, rx, ry = _janela_gaussiana(centro, raio)
    dx = X[janela] - centro[0]
    dy = Y[janela] - centro[1]
    q2 = (dx / rx)**2 + (dy / ry)**2
    # Mantém o pico em sigma e faz a cauda chegar suavemente a zero.
    cauda = np.clip((q2 - 4/9) / (1 - 4/9), 0, 1)
    corte = 1 - cauda**2 * (3 - 2*cauda)
    peso = np.exp(-0.5 * q2 / FATOR_SIGMA_RADIAL**2) * corte
    fator = intensidade / (max(rx, ry) * FATOR_SIGMA_RADIAL)
    ax[janela] += fator * peso * dx
    ay[janela] += fator * peso * dy


class Repulsao:
    """Ponto radial de interação: sinal +1 expulsa, sinal -1 atrai."""

    def __init__(self):
        self.centro = None
        self.segmentos = []
        self.impulsos = []
        # +1 = ponto de expulsão (botão esquerdo); -1 = ponto de atração
        # (botão direito). Definido em cada pressionar.
        self.sinal_campo = 1.0

    def pressionar(self, pos, raio, sinal=1.0):
        self.sinal_campo = 1.0 if sinal >= 0 else -1.0
        if self.centro is None and pos is not None:
            self.centro = pos
            if len(self.impulsos) < MAX_IMPULSOS_RADIAIS:
                self.impulsos.append((pos, raio, self.sinal_campo))

    def mover(self, pos, pressionado):
        if pos is None or not pressionado:
            self.soltar()
        if self.centro is not None and pos != self.centro:
            if len(self.segmentos) < MAX_SEGMENTOS:
                self.segmentos.append((self.centro, pos))
            self.centro = pos

    def soltar(self):
        self.centro = None
        self.segmentos.clear()

    def cancelar(self):
        self.soltar()
        self.impulsos.clear()

    def contribuir(self, u, v, ax, ay, X, Y, raio, dt_real, direcional=False, *, rho=1.0):
        """Aplica os saltos de velocidade e soma a aceleração do frame."""
        if 0 < dt_real <= INTERVALO_REAL_MAXIMO:
            for pos, alcance, sinal in self.impulsos:
                somar_repulsao(u, v, X, Y, pixel_para_fisico(*pos), alcance,
                              sinal * IMPULSO_RADIAL_INICIAL / rho)
            if self.centro is not None:
                pontos = [self.centro]
                if self.segmentos:
                    pontos, _, _ = _amostrar_trajetoria(self.segmentos, raio)
                intensidade = self.sinal_campo * INTENSIDADE_REPULSAO / len(pontos)
                for pos in pontos:
                    somar_repulsao(ax, ay, X, Y, pixel_para_fisico(*pos), raio, intensidade)
                if direcional:
                    limitar_norma(ax, ay, ACELERACAO_MAXIMA)
        self.limpar_frame()

    def limpar_frame(self):
        self.segmentos.clear()
        self.impulsos.clear()


def adicionar_gaussiana(campo, X, Y, centro, raio, quantidade, teto):
    """Deposita uma gaussiana que vai a zero com inclinação nula no raio."""
    janela, rx, ry = _janela_gaussiana(centro, raio)
    q2 = ((X[janela] - centro[0]) / rx)**2 + ((Y[janela] - centro[1]) / ry)**2
    t = np.clip((q2 - 4/9) / (1 - 4/9), 0, 1)
    destino = campo[janela]
    dose = quantidade * np.exp(-4.5 * q2) * (1 - t*t * (3 - 2*t))
    destino += np.minimum(dose, np.maximum(0.0, teto - destino))


def adicionar_pressao(p, X, Y, centro, raio, magnitude):
    adicionar_gaussiana(p, X, Y, centro, raio, magnitude, PRESSAO_MAXIMA)


def forca_pressao(p, ax, ay, intensidade=1.0):
    """Soma -grad(P) com diferenças centrais internas e unilaterais nas bordas."""
    dpx, dpy = np.gradient(p, Dx, Dy)
    ax -= FORCA_PRESSAO * intensidade * dpx
    ay -= FORCA_PRESSAO * intensidade * dpy


def relaxar_pressao(p, dt):
    """Decaimento exponencial do campo de pressão."""
    p *= exp(-DECAIMENTO_PRESSAO * dt)


class FonteLocal(Repulsao):
    """Reaproveita o estado de clique, retenção e trajetória de um gesto local."""

    def depositar(self, campo, X, Y, raio, impulso, continuo, deposito):
        for pos, alcance, _ in self.impulsos:
            deposito(campo, X, Y, pixel_para_fisico(*pos), alcance, impulso)
        if self.centro is not None and continuo:
            amostras = _amostrar_trajetoria(self.segmentos, raio) if self.segmentos else None
            pontos = amostras[0] if amostras is not None else [self.centro]
            for pos in pontos:
                deposito(campo, X, Y, pixel_para_fisico(*pos), raio, continuo / len(pontos))
        self.limpar_frame()


def adicionar_corante(c, X, Y, centro, raio, quantidade):
    adicionar_gaussiana(c, X, Y, centro, raio, quantidade, CONCENTRACAO_FONTE_MAXIMA)
