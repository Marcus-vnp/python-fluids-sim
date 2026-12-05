import numpy as np
import pygame as pg

from calcs import campo_horizontal, campo_rotacao, criar_grade, pixel_para_fisico
from default import DIFUSAO, ESCALA_TEMPO, FPS, INTERVALO_REAL_MAXIMO, Nx, Ny, RESOLUCAO
from default import DENSIDADES, DENSIDADE_INICIAL, FUNDO_VETORES, MODO_INICIAL
from default import MAGNITUDE_PRESSAO, TAXA_PRESSAO
from interacao import (
    Arraste, Repulsao, aceleracao_trajetoria, integrar_perturbacao,
    adicionar_pressao, forca_pressao, relaxar_pressao,
)
from render import desenhar_corante, desenhar_interacao, desenhar_vetores
from simulacao import avancar_intervalo

# Modos do mouse: esquerdo expulsa/direito atrai (O), força direcional (D)
# ou pontos de pressão no clique (P).
NOMES_MODO_MOUSE = {"pontos": "Pontos (O)", "direcional": "Direcional (D)",
                    "pressao": "Pressão (P)"}


def main():
    pg.init()
    tela = pg.display.set_mode(RESOLUCAO)
    grade_rgb = pg.Surface((Nx, Ny)).convert(tela)
    fonte = pg.font.SysFont("consolas", 16)
    relogio = pg.time.Clock()

    X, Y = criar_grade()
    campo_atual = "rotacao"
    u_base, v_base = campo_rotacao(X, Y)
    inicial = np.exp(-((X - X.mean())**2 + (Y - Y.mean())**2) / (2 * 0.15**2))
    c = inicial.copy()
    u_perturbado, v_perturbado = np.zeros_like(X), np.zeros_like(Y)
    ax, ay = np.zeros_like(X), np.zeros_like(Y)
    p = np.zeros_like(X)  # campo escalar de pressão
    arraste = Arraste()
    repulsao = Repulsao()
    pausado = False
    com_foco = True
    modo = MODO_INICIAL
    densidade = DENSIDADE_INICIAL
    modos = {pg.K_F1: "Corante", pg.K_F2: "Vetores", pg.K_F3: "Combinado"}
    teclas_modo_mouse = {pg.K_o: "pontos", pg.K_d: "direcional", pg.K_p: "pressao"}
    modo_mouse = "pontos"
    dt = 0.0

    while True:
        dt_real = relogio.tick(FPS) / 1000
        for evento in pg.event.get():
            if evento.type == pg.QUIT:
                pg.quit()
                return
            if evento.type in (pg.WINDOWLEAVE, pg.WINDOWFOCUSLOST):
                arraste.cancelar()
                repulsao.cancelar()
                arraste.cursor = None
                if evento.type == pg.WINDOWFOCUSLOST:
                    com_foco = False
            elif evento.type == pg.WINDOWFOCUSGAINED:
                com_foco = True
            elif evento.type == pg.KEYDOWN:
                if evento.key in modos:
                    modo = modos[evento.key]
                elif evento.key == pg.K_g:
                    densidade = (densidade + 1) % len(DENSIDADES)
                elif evento.key == pg.K_SPACE:
                    pausado = not pausado
                    arraste.cancelar()
                    repulsao.cancelar()
                elif evento.key in teclas_modo_mouse:
                    modo_mouse = teclas_modo_mouse[evento.key]
                    arraste.cancelar()
                    repulsao.cancelar()
                elif evento.key in (pg.K_r, pg.K_1, pg.K_2):
                    if evento.key == pg.K_r:
                        c = inicial.copy()
                    elif evento.key == pg.K_1:
                        campo_atual = "horizontal"
                        u_base, v_base = campo_horizontal()
                    else:
                        campo_atual = "rotacao"
                        u_base, v_base = campo_rotacao(X, Y)
                    u_perturbado.fill(0)
                    v_perturbado.fill(0)
                    p.fill(0)
                    arraste.cancelar()
                    repulsao.cancelar()
            elif evento.type == pg.MOUSEWHEEL and com_foco:
                arraste.ajustar_raio(evento.y)
            elif evento.type == pg.MOUSEBUTTONDOWN and evento.button == 1 and com_foco and not pausado:
                if modo_mouse == "direcional":
                    arraste.pressionar(evento.pos)
                elif modo_mouse == "pressao":
                    arraste.apontar(evento.pos)
                    if arraste.cursor is not None:
                        adicionar_pressao(p, X, Y, pixel_para_fisico(*arraste.cursor),
                                          arraste.raio, MAGNITUDE_PRESSAO)
                else:
                    arraste.apontar(evento.pos)
                    repulsao.pressionar(arraste.cursor, arraste.raio, +1.0)
            elif evento.type == pg.MOUSEBUTTONDOWN and evento.button == 3 and com_foco and not pausado:
                # ponto de atração (puxa para o centro)
                arraste.apontar(evento.pos)
                repulsao.pressionar(arraste.cursor, arraste.raio, -1.0)
            elif evento.type == pg.MOUSEBUTTONUP and evento.button == 3:
                repulsao.soltar()
            elif evento.type == pg.MOUSEMOTION and com_foco:
                arraste.apontar(evento.pos)
                if modo_mouse == "direcional":
                    arraste.mover(evento.pos, evento.buttons[0] and not pausado)
                    repulsao.mover(arraste.cursor, evento.buttons[2] and not pausado)
                elif modo_mouse == "pressao":
                    if evento.buttons[0] and not pausado and arraste.cursor is not None:
                        adicionar_pressao(p, X, Y, pixel_para_fisico(*arraste.cursor),
                                          arraste.raio, TAXA_PRESSAO * dt_real)
                    repulsao.mover(arraste.cursor, evento.buttons[2] and not pausado)
                else:
                    pressionado = (evento.buttons[0] or evento.buttons[2]) and not pausado
                    repulsao.mover(arraste.cursor, pressionado)
            elif evento.type == pg.MOUSEBUTTONUP and evento.button == 1:
                if modo_mouse == "direcional" and com_foco and not pausado:
                    arraste.mover(evento.pos, True)
                arraste.soltar()

        forca = (0.0, 0.0)
        avancando = np.isfinite(dt_real) and dt_real > 0 and not pausado
        if avancando:
            intervalo = min(dt_real, INTERVALO_REAL_MAXIMO) * ESCALA_TEMPO
            forca = aceleracao_trajetoria(arraste.segmentos, arraste.raio, dt_real, X, Y, ax, ay)
            repulsao.contribuir(u_perturbado, v_perturbado, ax, ay, X, Y,
                               arraste.raio, dt_real, forca != (0.0, 0.0))
            if modo_mouse == "pressao":
                forca_pressao(p, ax, ay)
            integrar_perturbacao(u_perturbado, v_perturbado, ax, ay, intervalo)
            relaxar_pressao(p, intervalo)
        else:
            repulsao.limpar_frame()
        u_total = u_base + u_perturbado
        v_total = v_base + v_perturbado
        if avancando:
            c, dt = avancar_intervalo(c, u_total, v_total, DIFUSAO, intervalo)
        arraste.segmentos.clear()

        nome_densidade, passo = DENSIDADES[densidade]
        if modo == "Vetores":
            tela.fill(FUNDO_VETORES)
        else:
            desenhar_corante(tela, grade_rgb, c)
        if modo != "Corante":
            desenhar_vetores(tela, u_total, v_total, passo, sobre_corante=modo == "Combinado")
        if arraste.anterior is None:
            forca = (0.0, 0.0)
        radial_ativo = repulsao.centro is not None
        direcional_ativo = arraste.anterior is not None
        desenhar_interacao(tela, arraste.cursor, arraste.raio, forca, radial_ativo)
        if modo_mouse == "direcional":
            interacoes = (("Inativo", "Direcional"), ("Atração (dir)", "Combinado"))
            nome_interacao = interacoes[radial_ativo][direcional_ativo]
        elif modo_mouse == "pressao":
            nome_interacao = ("Pressão (esq)" if pg.mouse.get_pressed()[0] and not pausado
                              else "Inativo")
        elif radial_ativo:
            nome_interacao = ("Expulsão (esq)" if repulsao.sinal_campo > 0
                              else "Atração (dir)")
        else:
            nome_interacao = "Inativo"
        estado = "PAUSADO" if pausado else "rodando"
        texto = f"Campo: {campo_atual} | dt: {dt:.4f} | {estado} | Raio: {arraste.raio} px"
        texto += f" | Modo: {modo}"
        if modo != "Corante":
            texto += f" | Densidade: {nome_densidade}"
        texto += f" | Mouse: {NOMES_MODO_MOUSE[modo_mouse]} | Interação: {nome_interacao}"
        tela.blit(fonte.render(texto, True, (230, 230, 230), FUNDO_VETORES), (10, 10))
        pg.display.flip()


if __name__ == "__main__":
    main()
