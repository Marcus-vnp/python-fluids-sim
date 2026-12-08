import numpy as np
import pygame as pg

from calcs import campo_base, criar_grade
from default import (
    ACELERACAO_MAXIMA, DENSIDADES, DOSE_CORANTE, ESCALA_TEMPO, FPS, FUNDO_VETORES,
    INTERVALO_REAL_MAXIMO, LARGURA_SIM, MAGNITUDE_PRESSAO, Nx, Ny, PASSO_RAIO,
    RAIO_MAXIMO, RAIO_MINIMO, REFERENCIA_CORANTE, RESOLUCAO, TAXA_CORANTE,
    TAXA_PRESSAO, VERTICAL,
)
from interacao import (
    Arraste, FonteLocal, Repulsao, aceleracao_trajetoria, adicionar_corante,
    adicionar_pressao, forca_pressao, integrar_perturbacao, limitar_norma, relaxar_pressao,
)
from menu import Menu
from parametros import Parametros
from render import desenhar_corante, desenhar_interacao, desenhar_vetores
from simulacao import avancar_intervalo, difundir_perturbacao


def main():
    pg.init()
    tela = pg.display.set_mode(RESOLUCAO)
    dominio = tela.subsurface((0, 0, LARGURA_SIM, VERTICAL))
    grade_rgb = pg.Surface((Nx, Ny)).convert(tela)
    fonte = pg.font.SysFont("consolas", 16)
    pequena = pg.font.SysFont("consolas", 14)
    relogio = pg.time.Clock()
    params = Parametros()
    menu = Menu(params, fonte, pequena)

    X, Y = criar_grade()
    campos = {}
    inicial = np.exp(-((X - X.mean())**2 + (Y - Y.mean())**2) / (2 * 0.15**2))
    c = inicial.copy()
    u, v, ax, ay, pressao = (np.zeros_like(X) for _ in range(5))
    arraste, expulsao, atracao, fonte_local = Arraste(), Repulsao(), Repulsao(), FonteLocal()
    gestos = (arraste, expulsao, atracao, fonte_local)
    pausado = False
    com_foco = True
    dt = 0.0
    tempo_limitado = False

    def cancelar():
        for gesto in gestos:
            gesto.cancelar()
        arraste.cursor = None

    def zerar_forcas():
        cancelar()
        u.fill(0)
        v.fill(0)
        pressao.fill(0)

    while True:
        dt_real = relogio.tick(FPS) / 1000
        for evento in pg.event.get():
            if evento.type == pg.QUIT:
                pg.quit()
                return
            consumido, acao = menu.evento(evento)
            if evento.type in (pg.WINDOWLEAVE, pg.WINDOWFOCUSLOST):
                cancelar()
                if evento.type == pg.WINDOWFOCUSLOST:
                    com_foco = False
            elif evento.type == pg.WINDOWFOCUSGAINED:
                com_foco = True
            elif consumido:
                cancelar()
                if acao == "pausa":
                    pausado = not pausado
                elif acao == "reset":
                    c[:] = inicial
                    zerar_forcas()
                elif acao == "padroes":
                    params = Parametros()
                    menu.params = params
                    zerar_forcas()
                elif acao:
                    attr, valor = acao.split(":", 1)
                    if attr == "campo":
                        zerar_forcas()
                    elif attr == "modo_mouse":
                        pressao.fill(0)
                    setattr(params, attr, int(valor) if attr == "densidade" else valor)
            elif evento.type == pg.MOUSEWHEEL and com_foco:
                if pg.mouse.get_pos()[0] < LARGURA_SIM:
                    params.raio = min(RAIO_MAXIMO, max(RAIO_MINIMO, params.raio + evento.y * PASSO_RAIO))
            elif evento.type == pg.MOUSEMOTION and com_foco:
                arraste.mover(evento.pos, bool(evento.buttons[0]) and not pausado)
                for gesto in (expulsao, fonte_local):
                    gesto.mover(arraste.cursor, bool(evento.buttons[0]) and not pausado)
                atracao.mover(arraste.cursor, bool(evento.buttons[2]) and not pausado)
            elif evento.type == pg.MOUSEBUTTONDOWN and com_foco and not pausado:
                arraste.apontar(evento.pos)
                if evento.button == 3:
                    atracao.pressionar(arraste.cursor, params.raio, -1)
                elif evento.button == 1:
                    if params.modo_mouse == "direcional":
                        arraste.pressionar(evento.pos)
                    elif params.modo_mouse == "pontos":
                        expulsao.pressionar(arraste.cursor, params.raio)
                    else:
                        fonte_local.pressionar(arraste.cursor, params.raio)
            elif evento.type == pg.MOUSEBUTTONUP:
                if evento.button == 1:
                    if arraste.anterior is not None:
                        arraste.mover(evento.pos, True)
                    arraste.soltar()
                    expulsao.soltar()
                    fonte_local.soltar()
                elif evento.button == 3:
                    atracao.soltar()

        forca = (0.0, 0.0)
        avancando = np.isfinite(dt_real) and dt_real > 0 and not pausado
        if avancando:
            intervalo = min(dt_real, INTERVALO_REAL_MAXIMO) * ESCALA_TEMPO
            tempo_limitado = dt_real > INTERVALO_REAL_MAXIMO
            forca = aceleracao_trajetoria(arraste.segmentos, params.raio, dt_real, X, Y, ax, ay)
            for gesto in (expulsao, atracao):
                gesto.contribuir(u, v, ax, ay, X, Y, params.raio, dt_real, rho=params.rho)
            if tempo_limitado:
                fonte_local.limpar_frame()
            elif params.modo_mouse == "pressao":
                fonte_local.depositar(pressao, X, Y, params.raio,
                                      MAGNITUDE_PRESSAO, TAXA_PRESSAO * intervalo, adicionar_pressao)
            elif params.modo_mouse == "insercao":
                fonte_local.depositar(c, X, Y, params.raio, DOSE_CORANTE * params.corante,
                                      TAXA_CORANTE * intervalo * params.corante, adicionar_corante)
            if params.modo_mouse == "pressao" and params.pressao:
                forca_pressao(pressao, ax, ay, params.pressao)
            ax /= params.rho
            ay /= params.rho
            limitar_norma(ax, ay, ACELERACAO_MAXIMA)
            integrar_perturbacao(u, v, ax, ay, intervalo)
            difundir_perturbacao(u, v, params.nu, intervalo)
            if params.modo_mouse == "pressao":
                relaxar_pressao(pressao, intervalo)
        else:
            for gesto in (expulsao, atracao, fonte_local):
                gesto.limpar_frame()
        arraste.segmentos.clear()
        if params.campo not in campos:
            campos[params.campo] = campo_base(params.campo, X, Y)
        u_base, v_base = campos[params.campo]
        u_total = params.intensidade * u_base + u
        v_total = params.intensidade * v_base + v
        if avancando:
            c, dt = avancar_intervalo(c, u_total, v_total, params.D, intervalo)

        if params.exibicao == "Vetores":
            dominio.fill(FUNDO_VETORES)
        elif params.escala == "fixa":
            desenhar_corante(dominio, grade_rgb, c, REFERENCIA_CORANTE)
        else:
            desenhar_corante(dominio, grade_rgb, c)
        if params.exibicao != "Corante":
            _, passo = DENSIDADES[params.densidade]
            desenhar_vetores(dominio, u_total, v_total, passo,
                             sobre_corante=params.exibicao == "Combinado")
        radial = expulsao.centro is not None or atracao.centro is not None
        desenhar_interacao(dominio, arraste.cursor, int(params.raio),
                           forca if arraste.anterior is not None else (0.0, 0.0), radial)
        menu.desenhar(tela, pausado)
        estado = "Pausado" if pausado else "Em execução"
        texto = f"{estado}  |  dt {dt:.4f} s  |  Raio {params.raio:.0f} px"
        if tempo_limitado:
            texto += "  |  Intervalo real limitado"
        dominio.blit(fonte.render(texto, True, (230, 230, 230), FUNDO_VETORES), (10, 10))
        pg.display.flip()


if __name__ == "__main__":
    main()
