"""Executar com python -m tests.ensaio_radial (cinco minutos em tempo real)."""

import os
from math import sin
from time import perf_counter
from unittest.mock import patch

os.environ.setdefault("SDL_VIDEODRIVER", "dummy")
os.environ.setdefault("SDL_AUDIODRIVER", "dummy")

import numpy as np
import pygame as pg

import main
from calcs import campo_horizontal, campo_rotacao, criar_grade
from default import PERTURBACAO_MAXIMA, Nx, Ny
from simulacao import calcular_dt
from tests.test_controles import controle


def executar():
    quadros = 0
    pico = 0.0
    pico_total = 0.0
    minimo, maximo = 1.0, 0.0
    fase_anterior = -1
    inicio = perf_counter()
    campo = campo_rotacao(*criar_grade())
    ler_eventos = pg.event.get
    avancar = main.avancar_intervalo

    def eventos():
        nonlocal fase_anterior, campo
        tempo = perf_counter() - inicio
        if tempo >= 301:
            return [pg.event.Event(pg.QUIT)]
        fase = int(tempo / 3)
        movimento = fase % 5
        pos = (640, 360)
        if movimento in (2, 3, 4):
            pos = round(640 + 220*sin(4*tempo)), round(360 + 135*sin(5*tempo))
        esquerdo, direito = True, movimento == 3
        lote = ler_eventos()
        if fase != fase_anterior:
            lote += [pg.event.Event(pg.MOUSEBUTTONUP, button=b, pos=pos) for b in (1, 3)]
            modos = ("Corante", "Vetores", "Combinado")
            campo = campo_rotacao(*criar_grade()) if fase % 2 == 0 else campo_horizontal()
            campo_nome = "rotacao" if fase % 2 == 0 else "horizontal"
            modo_mouse = "direcional" if movimento in (3, 4) else "pontos"
            lote += [controle(f"campo:{campo_nome}"), controle("reset"),
                     controle(f"exibicao:{modos[fase % 3]}"), controle(f"modo_mouse:{modo_mouse}")]
            lote += [pg.event.Event(pg.MOUSEWHEEL, y=y)
                     for y in (-100, (0, 9, 17)[fase % 3])]
            lote += [pg.event.Event(pg.MOUSEBUTTONDOWN, button=b, pos=pos)
                     for b, ativo in ((1, esquerdo), (3, direito)) if ativo]
            if movimento == 0:
                lote.append(pg.event.Event(pg.MOUSEBUTTONUP, button=1, pos=pos))
            fase_anterior = fase
        if movimento in (2, 3, 4):
            lote.append(pg.event.Event(pg.MOUSEMOTION, pos=pos, buttons=(esquerdo, 0, direito)))
        return lote

    def verificar(c, u, v, D, intervalo):
        nonlocal quadros, pico, pico_total, minimo, maximo
        novo, dt = avancar(c, u, v, D, intervalo)
        assert novo.shape == (Nx, Ny) and np.isfinite(novo).all()
        assert np.isfinite(u).all() and np.isfinite(v).all()
        assert 0 < dt <= calcular_dt(u, v, D)
        pico = max(pico, np.hypot(u-campo[0], v-campo[1]).max())
        pico_total = max(pico_total, np.hypot(u, v).max())
        minimo, maximo = min(minimo, novo.min()), max(maximo, novo.max())
        assert pico <= PERTURBACAO_MAXIMA + 1e-12 and 0 <= minimo <= maximo <= 1
        quadros += 1
        return novo, dt

    with patch.object(pg.event, "get", eventos), patch.object(main, "avancar_intervalo", verificar):
        main.main()
    duracao = perf_counter() - inicio
    assert duracao >= 300 and pico > 0
    print(f"{quadros} frames em {duracao:.3f} s | {quadros/duracao:.2f} FPS | "
          f"pico perturbado {pico:.6f} m/s | pico total {pico_total:.6f} m/s | "
          f"concentração [{minimo:.6f}, {maximo:.6f}]", flush=True)


if __name__ == "__main__":
    executar()
