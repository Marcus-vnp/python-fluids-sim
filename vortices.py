"""Vórtices pontuais de Lamb-Oseen: velocidade induzida, movimento mútuo e espalhamento viscoso.

Cada vórtice tem posição física (x, y), circulação gama (> 0 anti-horário) e núcleo rc2 = rc².
Velocidade tangencial: v = gama / (2 pi r) * (1 - exp(-r² / rc²)).
Viscosidade nu: rc² cresce 4·nu por segundo simulado.

As distâncias usam a escala isotrópica da tela (AJUSTE_X/Y), então o vórtice aparece circular
e o campo continua com divergência zero no domínio físico.
"""

import numpy as np

from calcs import amostrar
from default import (
    ALTURA_FISICA, AJUSTE_X, AJUSTE_Y, LARGURA_FISICA, MARGEM_VORTICE, MAX_VORTICES,
    NUCLEO_MAXIMO, PICO_LAMB_OSEEN, VELOCIDADE_VORTICE_MAXIMA, VELOCIDADE_VORTICE_MINIMA,
)

DOIS_PI = 2 * np.pi


def _induzida(px, py, x, y, gama, rc2):
    """Velocidade física induzida por todos os vórtices nos pontos (px, py)."""
    u = np.zeros_like(px)
    v = np.zeros_like(px)
    for xk, yk, gk, ck in zip(x, y, gama, rc2):
        dx = (px - xk) * AJUSTE_X
        dy = (py - yk) * AJUSTE_Y
        r2 = np.maximum(dx * dx + dy * dy, 1e-12)
        f = (gk / DOIS_PI) * (-np.expm1(-r2 / ck)) / r2
        u -= f * dy
        v += f * dx
    return u / AJUSTE_X, v / AJUSTE_Y


class Vortices:
    def __init__(self):
        self.limpar()

    def __len__(self):
        return len(self.x)

    def limpar(self):
        self.x = np.empty(0)
        self.y = np.empty(0)
        self.gama = np.empty(0)
        self.rc2 = np.empty(0)

    def adicionar(self, x, y, gama, nucleo):
        self.x = np.append(self.x, x)
        self.y = np.append(self.y, y)
        self.gama = np.append(self.gama, gama)
        self.rc2 = np.append(self.rc2, nucleo**2)
        excesso = len(self) - MAX_VORTICES
        if excesso > 0:                       # descarta os mais antigos
            self._filtrar(np.arange(len(self)) >= excesso)

    def _filtrar(self, manter):
        self.x, self.y = self.x[manter], self.y[manter]
        self.gama, self.rc2 = self.gama[manter], self.rc2[manter]

    def campo(self, X, Y):
        """Campo (u, v) induzido na grade, com a velocidade limitada para não quebrar o CFL."""
        if not len(self):
            return np.zeros_like(X), np.zeros_like(Y)
        u, v = _induzida(X, Y, self.x, self.y, self.gama, self.rc2)
        divisor = np.maximum(1.0, np.hypot(u * AJUSTE_X, v * AJUSTE_Y) / VELOCIDADE_VORTICE_MAXIMA)
        return u / divisor, v / divisor

    def _mutua(self, x, y):
        """Velocidade de cada vórtice induzida pelos outros (núcleos somados: par simétrico)."""
        if len(self) < 2:
            return np.zeros(len(self)), np.zeros(len(self))
        dx = (x[:, None] - x[None, :]) * AJUSTE_X          # [alvo, fonte]
        dy = (y[:, None] - y[None, :]) * AJUSTE_Y
        r2 = dx * dx + dy * dy
        nucleo = self.rc2[:, None] + self.rc2[None, :]
        f = (self.gama[None, :] / DOIS_PI) * (-np.expm1(-r2 / nucleo)) / np.maximum(r2, 1e-12)
        np.fill_diagonal(f, 0.0)
        return -(f * dy).sum(axis=1) / AJUSTE_X, (f * dx).sum(axis=1) / AJUSTE_Y

    def avancar(self, dt, nu, u_ext, v_ext):
        """Move os vórtices (RK2) no escoamento externo + indução mútua e espalha os núcleos."""
        if not len(self) or dt <= 0:
            return

        def velocidade(x, y):
            um, vm = self._mutua(x, y)
            return amostrar(u_ext, x, y) + um, amostrar(v_ext, x, y) + vm

        u1, v1 = velocidade(self.x, self.y)
        u2, v2 = velocidade(self.x + 0.5 * dt * u1, self.y + 0.5 * dt * v1)
        self.x = self.x + dt * u2
        self.y = self.y + dt * v2
        self.rc2 = self.rc2 + 4 * nu * dt
        self._podar()

    def _podar(self):
        nucleo = np.sqrt(self.rc2)
        pico = PICO_LAMB_OSEEN * np.abs(self.gama) / nucleo
        m = MARGEM_VORTICE
        vivo = ((self.x > -m) & (self.x < LARGURA_FISICA + m)
                & (self.y > -m) & (self.y < ALTURA_FISICA + m)
                & (pico >= VELOCIDADE_VORTICE_MINIMA) & (nucleo <= NUCLEO_MAXIMO))
        if not vivo.all():
            self._filtrar(vivo)
