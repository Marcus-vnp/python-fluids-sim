import numpy as np
import pygame as pg

from calcs import campo_horizontal, campo_rotacao, criar_grade, pixel_para_fisico
from default import (
    DIFUSAO, ESCALA_TEMPO, FPS, INTERVALO_REAL_MAXIMO, LARGURA_MENU,
    Nx, Ny, RESOLUCAO, VERTICAL,
    DENSIDADES, DENSIDADE_INICIAL, FUNDO_VETORES, MODO_INICIAL,
    MAGNITUDE_PRESSAO, TAXA_PRESSAO,
)
from interacao import (
    Arraste, Repulsao, aceleracao_trajetoria, integrar_perturbacao,
    adicionar_pressao, forca_pressao, relaxar_pressao,
)
from render import desenhar_corante, desenhar_interacao, desenhar_vetores
from simulacao import avancar_intervalo

AREA_SIM = RESOLUCAO[0] - LARGURA_MENU

# Cores do menu
COR_FUNDO_MENU = (10, 20, 26)
COR_SEPARADOR = (40, 70, 84)
COR_BOTAO = (28, 46, 58)
COR_BOTAO_SEL = (36, 120, 140)
COR_CABECALHO = (150, 200, 215)
COR_TEXTO = (230, 230, 230)

NOMES_MODO_MOUSE = {"pontos": "Pontos (esq: expulsa / dir: atrai)",
                    "direcional": "Direcional (arraste)",
                    "pressao": "Pressão (clique)"}


def construir_menu():
    """Monta a lista de botões do painel lateral."""
    botoes = []
    y = 18

    def cabecalho(titulo):
        nonlocal y
        botoes.append({"rect": pg.Rect(AREA_SIM + 20, y, 240, 20),
                       "cabecalho": titulo})
        y += 26

    def radio(grupo, valor, rotulo):
        nonlocal y
        botoes.append({"rect": pg.Rect(AREA_SIM + 20, y, 240, 26),
                       "grupo": grupo, "valor": valor, "rotulo": rotulo})
        y += 30

    def acao(rotulo, nome):
        nonlocal y
        botoes.append({"rect": pg.Rect(AREA_SIM + 20, y, 240, 26),
                       "acao": nome, "rotulo": rotulo})
        y += 30

    botoes.append({"rect": pg.Rect(AREA_SIM + 20, y, 240, 24),
                   "cabecalho": "MENU"})
    y += 34

    cabecalho("Modo do mouse")
    radio("modo_mouse", "pontos", "Pontos (expulsão/atração)")
    radio("modo_mouse", "direcional", "Força direcional")
    radio("modo_mouse", "pressao", "Pontos de pressão")

    cabecalho("Exibição")
    radio("exibicao", "Corante", "Corante")
    radio("exibicao", "Vetores", "Vetores")
    radio("exibicao", "Combinado", "Combinado")

    cabecalho("Campo vetorial")
    radio("campo", "rotacao", "Rotação")
    radio("campo", "horizontal", "Horizontal")

    cabecalho("Densidade dos vetores")
    radio("densidade", 0, "Baixa")
    radio("densidade", 1, "Média")
    radio("densidade", 2, "Alta")

    cabecalho("Controle")
    acao("Pausar / Retomar", "pausa")
    acao("Resetar corante e campo", "reset")
    return botoes


def main():
    pg.init()
    tela = pg.display.set_mode(RESOLUCAO)
    grade_rgb = pg.Surface((Nx, Ny)).convert(tela)
    fonte = pg.font.SysFont("consolas", 16)
    fonte_titulo = pg.font.SysFont("consolas", 18, bold=True)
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
    botoes_menu = construir_menu()
    pausado = False
    com_foco = True
    modo = MODO_INICIAL
    densidade = DENSIDADE_INICIAL
    modo_mouse = "pontos"
    dt = 0.0

    def acionar(botao):
        """Executa a ação associada a um botão do menu."""
        nonlocal modo, modo_mouse, densidade, pausado, campo_atual
        alvo = botao.get("acao")
        if alvo is None:
            return
        if alvo == "pausa":
            pausado = not pausado
            arraste.cancelar()
            repulsao.cancelar()
        elif alvo == "reset":
            c[:] = inicial
            u_perturbado.fill(0)
            v_perturbado.fill(0)
            p.fill(0)
            arraste.cancelar()
            repulsao.cancelar()

    def selecionar(botao):
        """Aplica a opção de um botão de seleção (radio)."""
        nonlocal modo, modo_mouse, densidade, campo_atual, u_base, v_base
        grupo, valor = botao["grupo"], botao["valor"]
        if grupo == "modo_mouse":
            modo_mouse = valor
            arraste.cancelar()
            repulsao.cancelar()
        elif grupo == "exibicao":
            modo = valor
        elif grupo == "campo":
            campo_atual = valor
            if valor == "horizontal":
                u_base, v_base = campo_horizontal()
            else:
                u_base, v_base = campo_rotacao(X, Y)
            u_perturbado.fill(0)
            v_perturbado.fill(0)
            p.fill(0)
            arraste.cancelar()
            repulsao.cancelar()
        elif grupo == "densidade":
            densidade = valor

    def selecionado(botao):
        grupo, valor = botao["grupo"], botao["valor"]
        return {"modo_mouse": modo_mouse, "exibicao": modo,
                "campo": campo_atual, "densidade": densidade}[grupo] == valor

    def desenhar_menu():
        pg.draw.rect(tela, COR_FUNDO_MENU, (AREA_SIM, 0, LARGURA_MENU, VERTICAL))
        pg.draw.line(tela, COR_SEPARADOR, (AREA_SIM, 0), (AREA_SIM, VERTICAL), 2)
        for botao in botoes_menu:
            rect = botao["rect"]
            if "cabecalho" in botao:
                cor = COR_CABECALHO if botao["cabecalho"] != "MENU" else COR_TEXTO
                fonte_usada = fonte_titulo if botao["cabecalho"] == "MENU" else fonte
                tela.blit(fonte_usada.render(botao["cabecalho"], True, cor), rect)
                continue
            if "grupo" in botao:
                cor = COR_BOTAO_SEL if selecionado(botao) else COR_BOTAO
            else:
                cor = COR_BOTAO
            pg.draw.rect(tela, cor, rect, border_radius=4)
            tela.blit(fonte.render(botao["rotulo"], True, COR_TEXTO),
                      (rect.x + 8, rect.y + 5))

    def no_menu(pos):
        return pos[0] >= AREA_SIM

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
            elif evento.type == pg.MOUSEBUTTONDOWN and evento.button == 1 and com_foco:
                if no_menu(evento.pos):
                    for botao in botoes_menu:
                        if "cabecalho" not in botao and botao["rect"].collidepoint(evento.pos):
                            if "grupo" in botao:
                                selecionar(botao)
                            else:
                                acionar(botao)
                            break
                elif not pausado:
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
            elif evento.type == pg.MOUSEBUTTONDOWN and evento.button == 3 and com_foco:
                if not no_menu(evento.pos) and not pausado:
                    arraste.apontar(evento.pos)
                    repulsao.pressionar(arraste.cursor, arraste.raio, -1.0)
            elif evento.type == pg.MOUSEBUTTONUP and evento.button == 3:
                repulsao.soltar()
            elif evento.type == pg.MOUSEMOTION and com_foco:
                if no_menu(evento.pos):
                    arraste.apontar((-1, -1))
                    repulsao.soltar()
                    continue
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
                if not pausado and not no_menu(evento.pos) and modo_mouse == "direcional":
                    arraste.mover(evento.pos, True)
                arraste.soltar()
            elif evento.type == pg.MOUSEWHEEL and com_foco:
                if pg.mouse.get_pos()[0] < AREA_SIM:
                    arraste.ajustar_raio(evento.y)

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
        desenhar_interacao(tela, arraste.cursor, arraste.raio, forca, radial_ativo)
        if modo_mouse == "direcional":
            nome_interacao = ("Direcional" if arraste.anterior is not None
                              else ("Atração (dir)" if radial_ativo else "Inativo"))
        elif modo_mouse == "pressao":
            nome_interacao = ("Pressão (esq)" if pg.mouse.get_pressed()[0] and not pausado
                              else ("Atração (dir)" if radial_ativo else "Inativo"))
        elif radial_ativo:
            nome_interacao = ("Expulsão (esq)" if repulsao.sinal_campo > 0
                              else "Atração (dir)")
        else:
            nome_interacao = "Inativo"
        desenhar_menu()
        estado = "PAUSADO" if pausado else "rodando"
        texto = f"Campo: {campo_atual} | dt: {dt:.4f} | {estado} | Raio: {arraste.raio} px"
        texto += f" | Interação: {nome_interacao}"
        tela.blit(fonte.render(texto, True, (230, 230, 230), FUNDO_VETORES), (10, 10))
        pg.display.flip()


if __name__ == "__main__":
    main()
