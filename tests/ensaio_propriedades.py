"""Ensaio de cinco minutos com o loop e o menu reais, usando SDL dummy."""

import os
from math import cos, sin
from time import perf_counter
from unittest.mock import patch

os.environ.setdefault("SDL_VIDEODRIVER", "dummy")
os.environ.setdefault("SDL_AUDIODRIVER", "dummy")

import numpy as np
import pygame as pg

import main
from default import CONCENTRACAO_FONTE_MAXIMA, Nx, Ny
from menu import Menu
from parametros import Parametros
from simulacao import calcular_dt


def executar():
    menu = Menu(Parametros(), None, None)
    quadro = 0
    ultima_fase = -1
    pico_c = pico_v = 0.0
    inicio = perf_counter()
    avancar = main.avancar_intervalo

    def clique(pos):
        return pg.event.Event(pg.MOUSEBUTTONDOWN, pos=pos, button=1)

    def eventos():
        nonlocal ultima_fase
        tempo = perf_counter() - inicio
        if tempo >= 301:
            return [pg.event.Event(pg.QUIT)]
        fase = int(tempo / 3)
        pos = round(490 + 180*sin(tempo*4)), round(360 + 115*cos(tempo*5))
        eventos_quadro = []
        if fase != ultima_fase:
            for botao in (1, 3):
                eventos_quadro.append(pg.event.Event(pg.MOUSEBUTTONUP, button=botao, pos=pos))
            eventos_quadro.append(clique(menu.botoes[1].rect.center))
            seletor = menu.seletores[fase % 4 // 2]
            eventos_quadro.append(clique(seletor.rects[fase % 2].center))
            exibicao = next(s for s in menu.seletores if s.attr == "exibicao")
            eventos_quadro.append(clique(exibicao.rects[fase % 3].center))
            seletores_campo = [s for s in menu.seletores if s.attr == "campo"]
            eventos_quadro.append(clique(seletores_campo[(fase % 9)//3].rects[fase % 3].center))
            for s in menu.sliders:
                lado = s.trilha.right if fase % 2 else s.trilha.left
                ponto = (lado, s.trilha.centery)
                eventos_quadro.extend([clique(ponto), pg.event.Event(pg.MOUSEBUTTONUP, button=1, pos=ponto)])
            eventos_quadro.append(clique(pos))
            if fase % 3 == 0:
                eventos_quadro.append(pg.event.Event(pg.MOUSEBUTTONDOWN, button=3, pos=pos))
            ultima_fase = fase
        if fase % 4 != 2:
            eventos_quadro.append(pg.event.Event(pg.MOUSEMOTION, pos=pos, buttons=(1, 0, fase % 3 == 0)))
        return eventos_quadro

    def verificar(c, u, v, D, intervalo):
        nonlocal quadro, pico_c, pico_v
        novo, dt = avancar(c, u, v, D, intervalo)
        assert novo.shape == (Nx, Ny) and np.isfinite(novo).all()
        assert np.isfinite(u).all() and np.isfinite(v).all() and 0 < dt <= calcular_dt(u, v, D)
        assert 0 <= novo.min() <= novo.max() <= CONCENTRACAO_FONTE_MAXIMA + 1e-12
        pico_c = max(pico_c, novo.max())
        pico_v = max(pico_v, np.hypot(u, v).max())
        quadro += 1
        return novo, dt

    with patch.object(pg.event, "get", eventos), patch.object(main, "avancar_intervalo", verificar):
        main.main()
    duracao = perf_counter() - inicio
    assert duracao >= 300 and pico_c > 1 and pico_v > 0
    print(f"{quadro} quadros em {duracao:.3f} s | {quadro/duracao:.2f} FPS | "
          f"pico c={pico_c:.6f} | pico V={pico_v:.6f} m/s", flush=True)


if __name__ == "__main__":
    executar()
