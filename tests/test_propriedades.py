import unittest
from unittest.mock import patch

import numpy as np
import pygame as pg

import main
from calcs import CAMPOS_BASE, campo_base, celula_para_pixel, criar_grade, pixel_para_celula, pixel_para_fisico
from default import CONCENTRACAO_FONTE_MAXIMA, LARGURA_SIM, Nx, Ny, VERTICAL
from interacao import adicionar_pressao, forca_pressao
from menu import Menu
from parametros import Parametros
from simulacao import avancar_intervalo, calcular_dt, difundir_perturbacao
from test_controles import clicar, controle, executar_frames, mover


def slider(attr, fracao):
    s = next(s for s in Menu(Parametros(), None, None).sliders if s.attr == attr)
    pos = (s.trilha.x + round(fracao * s.trilha.w), s.trilha.centery)
    return [clicar(pos), pg.event.Event(pg.MOUSEBUTTONUP, pos=pos, button=1)]


def direita(pos):
    return pg.event.Event(pg.MOUSEBUTTONDOWN, pos=pos, button=3)


def soltar(pos):
    return pg.event.Event(pg.MOUSEBUTTONUP, pos=pos, button=1)


class PropriedadesNumericas(unittest.TestCase):
    def test_difusao_e_subpassos(self):
        c = np.zeros((Nx, Ny))
        c[Nx//2, Ny//2] = 1
        u = np.zeros_like(c)
        sem, dt_sem = avancar_intervalo(c, u, u, 0, 0.01875)
        com, dt_com = avancar_intervalo(c, u, u, 0.005, 0.01875)
        np.testing.assert_array_equal(sem, c)
        self.assertGreater(np.count_nonzero(com), 5)
        self.assertLess(com.max(), 1)
        self.assertLess(dt_com, dt_sem)

    def test_viscosidade_zero_e_alta(self):
        u = np.zeros((Nx, Ny))
        u[0, Ny//2] = 1
        original = u.copy()
        v = -u
        difundir_perturbacao(u, v, 0, 0.01875)
        np.testing.assert_array_equal(u, original)
        difundir_perturbacao(u, v, 0.005, 0.01875)
        self.assertGreater(u[1, Ny//2], 0)
        self.assertFalse(u[-1].any())
        self.assertLess(np.abs(np.diff(u, axis=0)).max(), 1)
        self.assertAlmostEqual(u.sum(), 1)
        np.testing.assert_array_equal(v, -u)

    def test_pressao_gradiente_e_bordas(self):
        X, Y = criar_grade()
        p, ax, ay = [np.zeros_like(X) for _ in range(3)]
        adicionar_pressao(p, X, Y, pixel_para_fisico(0, 360), 100, 1)
        forca_pressao(p, ax, ay)
        self.assertGreater(ax[3, Ny//2], 0)
        self.assertGreater(ay[3, Ny//2+2], 0)
        self.assertFalse(ax[-1].any() or ay[-1].any())

    def test_campos_e_conversao_no_dominio_visivel(self):
        X, Y = criar_grade()
        x, y = X-0.5, Y-0.5
        zero = np.zeros_like(X)
        esperado = [(zero, zero), (zero+1, zero), (zero, zero+1), (y, -x),
                    (-y, x), (x, -y), (x, y), (-x, -y), (y, zero)]
        for (_, nome), componentes in zip(CAMPOS_BASE, esperado):
            np.testing.assert_allclose(campo_base(nome, X, Y), componentes, atol=1e-14)
        for no in ((0, 0), (Nx-1, Ny-1), (48, 30)):
            self.assertEqual(pixel_para_celula(*celula_para_pixel(*no)), no)
        self.assertEqual(celula_para_pixel(Nx-1, 0), (LARGURA_SIM-1, VERTICAL-1))


class PropriedadesNoLoop(unittest.TestCase):
    pos = (500, 350)

    def test_sliders_modificam_o_campo_e_a_difusao_em_execucao(self):
        with patch.object(main, "avancar_intervalo", wraps=main.avancar_intervalo) as solver:
            campos, _, _ = executar_frames([
                [controle("campo:horizontal")], [*slider("intensidade", 0), *slider("D", 1)],
                slider("intensidade", 1),
            ])
        np.testing.assert_array_equal(campos[0][0], 1)
        np.testing.assert_array_equal(campos[1], 0)
        np.testing.assert_array_equal(campos[2][0], 2)
        self.assertEqual(solver.call_args_list[1].args[3], 0.005)

    def test_densidade_escala_as_forcas_e_impulsos(self):
        pos = self.pos
        for modo, gesto in (
            ("direcional", [[clicar(pos)], [mover((505, 350))]]),
            ("pontos", [[clicar(pos), soltar(pos)], []]),
            ("pontos", [[direita(pos)], []]),
            ("pressao", [[clicar(pos), soltar(pos)], []]),
        ):
            with self.subTest(modo=modo, gesto=gesto[0]):
                def campo(rho):
                    lote = [controle("campo:nulo"), *slider("rho", (rho-0.5)/2.5)]
                    # Pressão baixa garante que a comparação fique abaixo do teto.
                    if modo == "pressao":
                        lote += slider("pressao", 0.02)
                    campos, _, _ = executar_frames([lote, *gesto], modo_mouse=modo)
                    return campos[-1]
                leve, denso = campo(0.5), campo(3)
                self.assertGreater(np.linalg.norm(leve), 0)
                np.testing.assert_allclose(leve, 6*denso, atol=1e-12)

    def test_pressao_estatica_excita_o_campo_e_reset_limpa(self):
        pos = self.pos
        campos, _, _ = executar_frames([
            [controle("campo:nulo")], [clicar(pos)], [], [], [soltar(pos)], [controle("reset")], [],
        ], modo_mouse="pressao")
        self.assertGreater(np.linalg.norm(campos[3]), np.linalg.norm(campos[1]))
        np.testing.assert_array_equal(campos[-1], 0)

    def test_corante_por_clique_retencao_e_deslocamento(self):
        pos = (720, 360)
        lotes = [[controle("campo:nulo"), *slider("D", 0)],
                 [clicar(pos)], [], [mover((830, 360))], [soltar((830, 360))], []]
        campos, corantes, _ = executar_frames(lotes, modo_mouse="insercao")
        np.testing.assert_array_equal(campos, 0)
        self.assertGreater(corantes[1].sum(), corantes[0].sum())
        self.assertGreater(corantes[2].sum(), corantes[1].sum())
        i, j = pixel_para_celula(800, 360)
        self.assertGreater(corantes[3][i, j], corantes[2][i, j])
        np.testing.assert_array_equal(corantes[-1], corantes[-2])
        self.assertLessEqual(corantes[-1].max(), CONCENTRACAO_FONTE_MAXIMA)
        _, clique, _ = executar_frames([lotes[0], [clicar(pos), soltar(pos)]], modo_mouse="insercao")
        self.assertGreater(clique[1].sum(), clique[0].sum())

    def test_fonte_estatica_quase_independente_da_taxa(self):
        finais = []
        for fps, ms in ((25, 40), (50, 20), (100, 10)):
            pos = self.pos
            lotes = [[controle("campo:nulo"), *slider("D", 0), clicar(pos)]] + [[] for _ in range(fps - 1)]
            _, corantes, _ = executar_frames(lotes, [ms]*fps, modo_mouse="insercao")
            finais.append(corantes[-1])
        for c in finais[1:]:
            np.testing.assert_allclose(c, finais[0], atol=1e-12)

    def test_painel_nao_dispara_interacao_e_padroes_funcionam(self):
        campos, _, indicadores = executar_frames([
            [controle("campo:nulo"), controle("padroes")], [clicar(self.pos)],
            [mover((LARGURA_SIM+2, 400))], [mover(self.pos)], [],
        ], modo_mouse="pontos")
        np.testing.assert_array_equal(campos[0], campo_base("rotacao", *criar_grade()))
        self.assertTrue(indicadores[1][3])
        self.assertFalse(indicadores[2][3] or indicadores[3][3])
        self.assertLess(np.linalg.norm(campos[-1]-campos[0]), np.linalg.norm(campos[1]-campos[0]))

    def test_limites_combinar_campos_e_propriedades(self):
        lotes = [[controle("campo:horizontal"), *slider("intensidade", 1),
                  *slider("D", 1), *slider("nu", 1), *slider("rho", 0),
                  *slider("pressao", 1), clicar(self.pos), direita(self.pos)]]
        lotes += [[] for _ in range(20)]
        campos, corantes, _ = executar_frames(lotes, [50]*len(lotes), modo_mouse="pressao")
        self.assertTrue(np.isfinite(campos).all() and np.isfinite(corantes).all())
        self.assertGreaterEqual(np.min(corantes), 0)
        self.assertLessEqual(np.max(np.hypot(*campos[-1])), 4)
        self.assertLessEqual(calcular_dt(*campos[-1], 0.005, nu=0.005), 0.012)
