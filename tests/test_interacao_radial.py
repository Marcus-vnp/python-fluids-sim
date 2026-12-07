import unittest
from math import exp
from unittest.mock import patch

import numpy as np
import pygame as pg

import main
from calcs import campo_horizontal, campo_rotacao, criar_grade, pixel_para_fisico
from default import (
    ACELERACAO_MAXIMA, AMORTECIMENTO, DIFUSAO, Dx, Dy, ESCALA_TEMPO,
    IMPULSO_RADIAL_INICIAL, INTENSIDADE_REPULSAO, LARGURA_SIM,
    MAX_IMPULSOS_RADIAIS, PERTURBACAO_MAXIMA, RAIO_INICIAL, RAIO_MINIMO,
)
from interacao import Repulsao, integrar_perturbacao, somar_repulsao
from simulacao import avancar_intervalo
from test_controles import clicar, executar_frames as observar_frames, controle


CENTRO = (640, 360)


def radial(pos=CENTRO, pressionado=True, botao=1):
    tipo = pg.MOUSEBUTTONDOWN if pressionado else pg.MOUSEBUTTONUP
    return pg.event.Event(tipo, button=botao, pos=pos)


def mover_radial(pos, esquerdo=True, direito=False):
    return pg.event.Event(pg.MOUSEMOTION, pos=pos, buttons=(esquerdo, 0, direito))


def executar_frames(lotes, tempos=None):
    return observar_frames(lotes, tempos, modo_mouse="pontos")


class ModeloRadial(unittest.TestCase):
    def test_centro_pico_simetria_e_corte_suave(self):
        # Grade analítica na linha central, com amostras até depois do corte.
        x = np.broadcast_to(np.arange(13)[:, None] * Dx, (13, 13))
        y = np.broadcast_to(np.arange(13) * Dy, (13, 13))
        raio = 6 * (LARGURA_SIM - 1) * Dx
        ax, ay = np.zeros_like(y), np.zeros_like(y)
        somar_repulsao(ax, ay, x, y, (6*Dx, 6*Dy), raio, INTENSIDADE_REPULSAO)
        linha = ax[:, 6]
        self.assertEqual(linha[6], 0)
        np.testing.assert_allclose(linha[6:], -linha[6::-1], atol=1e-13)
        self.assertTrue(np.all(np.diff(linha[6:9]) > 0))
        self.assertTrue(np.all(np.diff(linha[8:]) < 0))
        self.assertAlmostEqual(linha[-1], 0)
        np.testing.assert_array_equal(ay[:, 6], 0)
        self.assertTrue(np.isfinite(ax).all() and np.isfinite(ay).all())

    def test_conversao_e_corte_no_canto_sem_contorno_periodico(self):
        X, Y = criar_grade()
        ax, ay = np.zeros_like(X), np.zeros_like(Y)
        centro = pixel_para_fisico(0, 0)
        somar_repulsao(ax, ay, X, Y, centro, RAIO_INICIAL, INTENSIDADE_REPULSAO)
        self.assertEqual(centro, (0, 1))
        self.assertGreater(ax[2, -3], 0)
        self.assertLess(ay[2, -3], 0)
        dx, dy = X-centro[0], Y-centro[1]
        np.testing.assert_allclose(ax*dy, ay*dx, atol=1e-14)
        dist = np.hypot(dx*(LARGURA_SIM - 1), dy*719)
        self.assertFalse(np.any(ax[dist >= RAIO_INICIAL]))
        self.assertFalse(np.any(ay[dist >= RAIO_INICIAL]))

    def test_trajetoria_longa_cobre_o_caminho(self):
        r = Repulsao()
        r.pressionar((150, 360), RAIO_MINIMO)
        r.mover((880, 360), True)
        X, Y = criar_grade()
        u, v, ax, ay = (np.zeros_like(X) for _ in range(4))
        r.contribuir(u, v, ax, ay, X, Y, RAIO_MINIMO, 1/60, False)
        self.assertTrue(np.all(ay[21:108, 37] > 0))
        self.assertFalse(ay[0].any() or ay[-1].any())
        self.assertGreater(ay[64, 37], 0)

    def test_limites_do_quadro_e_composicao(self):
        r = Repulsao()
        for _ in range(30):
            r.pressionar(CENTRO, RAIO_INICIAL)
            r.soltar()
        self.assertEqual(len(r.impulsos), MAX_IMPULSOS_RADIAIS)
        X, Y = criar_grade()
        u, v, ax, ay = (np.zeros_like(X) for _ in range(4))
        ax.fill(ACELERACAO_MAXIMA)
        r.pressionar(CENTRO, RAIO_INICIAL)
        r.contribuir(u, v, ax, ay, X, Y, RAIO_INICIAL, 1/60, True)
        self.assertLessEqual(np.hypot(ax, ay).max(), ACELERACAO_MAXIMA + 1e-12)
        self.assertFalse(r.impulsos)
        self.assertGreater(np.hypot(u, v).max(), PERTURBACAO_MAXIMA)
        integrar_perturbacao(u, v, ax, ay, 0.016 * ESCALA_TEMPO)
        self.assertAlmostEqual(np.hypot(u, v).max(), PERTURBACAO_MAXIMA)


class ControlesRadiais(unittest.TestCase):
    def test_clique_no_mesmo_frame_e_residual_sem_novo_impulso(self):
        campos, corante, indicadores = executar_frames([
            [], [radial(), radial(pressionado=False)], [], [],
        ])
        base = campos[0]
        pico = np.hypot(*(campos[1]-base)).max()
        self.assertGreater(pico, 0.7)
        fator = exp(-AMORTECIMENTO * 0.016 * ESCALA_TEMPO)
        for i in (2, 3):
            np.testing.assert_allclose(campos[i]-base, (campos[i-1]-base)*fator, atol=1e-14)
        self.assertFalse(indicadores[1][3])

        # Reproduz o quadro do clique usando apenas o solver com o campo observado.
        previsto, _ = avancar_intervalo(corante[0], *campos[1], DIFUSAO, 0.016*ESCALA_TEMPO)
        np.testing.assert_array_equal(corante[1], previsto)
        _, controle, _ = executar_frames([[], [], [], []])
        self.assertGreater(np.max(np.abs(corante[-1]-controle[-1])), 0.02)

    def test_estatico_tem_um_impulso_e_acelera_independentemente_da_taxa(self):
        resultado = []
        for fps, tempo in ((25, 40), (50, 20), (100, 10)):
            campos, corante, indicadores = executar_frames(
                [[radial()], *([[]] * (fps-1))], [tempo]*fps,
            )
            base = campo_rotacao(*criar_grade())
            X, Y = criar_grade()
            ax, ay = np.zeros_like(X), np.zeros_like(Y)
            somar_repulsao(ax, ay, X, Y, pixel_para_fisico(*CENTRO), RAIO_INICIAL,
                          INTENSIDADE_REPULSAO)
            fator = exp(-AMORTECIMENTO * ESCALA_TEMPO)
            esperado = np.array([ax, ay]) * (
                fator*IMPULSO_RADIAL_INICIAL/INTENSIDADE_REPULSAO + (1-fator)/AMORTECIMENTO
            )
            np.testing.assert_allclose(campos[-1]-base, esperado, atol=1e-12)
            self.assertTrue(indicadores[-1][3])
            resultado.append(corante[-1])
        np.testing.assert_allclose(resultado[0], resultado[-1], atol=0.022)

    def test_ambos_os_botoes_somam_contribuicoes(self):
        fim = (660, 360)
        base = campo_rotacao(*criar_grade())
        lotes = [
            [[clicar(CENTRO)], [mover_radial(fim, True, False)]],
            [[radial(botao=3)], [mover_radial(fim, False, True)]],
            [[clicar(CENTRO), radial(botao=3)], [mover_radial(fim, True, True)]],
        ]
        campos = [observar_frames(lote)[0][-1] for lote in lotes]
        np.testing.assert_allclose(campos[2]-base, campos[0]+campos[1]-2*np.array(base),
                                   atol=1e-14)

    def test_cancelamento_e_rearme_explicito(self):
        for cancelar, recuperar in (
            (pg.event.Event(pg.WINDOWFOCUSLOST), pg.event.Event(pg.WINDOWFOCUSGAINED)),
            (pg.event.Event(pg.WINDOWLEAVE), None),
            (mover_radial((-1, 2)), None),
            (controle("pausa"), controle("pausa")),
            (controle("reset"), None),
            (controle("campo:horizontal"), None),
        ):
            with self.subTest(tipo=cancelar.type, tecla=getattr(cancelar, "key", None)):
                lotes = [
                    [radial()], [cancelar], [recuperar] if recuperar else [],
                    [mover_radial((940, 580))], [radial((940, 580))],
                ]
                campos, _, indicadores = executar_frames(lotes)
                self.assertEqual([i[3] for i in indicadores], [True, False, False, False, True])
                if cancelar.type == pg.MOUSEBUTTONDOWN and cancelar.pos in (
                    controle("reset").pos, controle("campo:horizontal").pos
                ):
                    base = (campo_horizontal() if cancelar.pos == controle("campo:horizontal").pos
                            else campo_rotacao(*criar_grade()))
                    np.testing.assert_array_equal(campos[-2], base)

    def test_tempos_invalidos_e_excessivos_descartam_impulsos(self):
        campos, _, _ = executar_frames([
            [radial(), radial(pressionado=False)], [radial(), radial(pressionado=False)],
            [radial(), radial(pressionado=False)], [radial(), radial(pressionado=False)], [],
        ], [0, float("nan"), float("inf"), 150, 16])
        for campo in campos:
            np.testing.assert_array_equal(campo, campo_rotacao(*criar_grade()))

    def test_raio_modos_densidade_e_campo_desenhado(self):
        wheel = pg.event.Event(pg.MOUSEWHEEL, y=-100)
        lotes = [[wheel, controle("exibicao:Vetores"), radial()], [controle("densidade:2")],
                 [controle("densidade:0"), controle("exibicao:Combinado"), mover_radial((690, 310))],
                 [controle("exibicao:Corante"), radial(pressionado=False)]]
        with patch.object(main, "desenhar_vetores", wraps=main.desenhar_vetores) as vetores:
            campos, corante, indicadores = executar_frames(lotes)
        self.assertEqual([chamada.args[3] for chamada in vetores.call_args_list], [4, 2, 8])
        self.assertEqual(len(corante), 2)
        self.assertTrue(all(i[1] == RAIO_MINIMO for i in indicadores))
        for chamada, campo in zip(vetores.call_args_list, campos):
            np.testing.assert_array_equal(chamada.args[1:3], campo)
        delta = campos[0] - campo_rotacao(*criar_grade())
        X, Y = criar_grade()
        x, y = pixel_para_fisico(*CENTRO)
        fora = np.hypot((X-x)*(LARGURA_SIM - 1), (Y-y)*719) >= RAIO_MINIMO
        self.assertFalse(delta[:, fora].any())
        self.assertLessEqual(np.hypot(*delta).max(), PERTURBACAO_MAXIMA)

    def test_pressao_prolongada_se_aproxima_de_velocidade_limitada(self):
        quadros = [[radial()]] + [[] for _ in range(145)]
        campos, corante, _ = executar_frames(quadros, [40]*len(quadros))
        base = campo_rotacao(*criar_grade())
        pico = max(np.hypot(*(campo-base)).max() for campo in campos)
        self.assertGreater(pico, 1.8)
        self.assertLessEqual(pico, PERTURBACAO_MAXIMA)
        self.assertTrue(np.isfinite(corante).all())
        self.assertGreaterEqual(np.min(corante), 0)
