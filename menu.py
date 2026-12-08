"""Controles por mouse para o painel lateral direito."""

import math

import pygame as pg

from calcs import CAMPOS_BASE
from default import DIFUSAO_MAXIMA, LARGURA_MENU, LARGURA_SIM, RAIO_MAXIMO, RAIO_MINIMO, VERTICAL, VISCOSIDADE_MAXIMA

FUNDO = (22, 27, 31)
BORDA = (52, 60, 66)
TEXTO = (230, 234, 235)
SUAVE = (140, 152, 158)
TRILHA = (62, 72, 78)
DESTAQUE = (111, 224, 247)
BOTAO = (40, 49, 55)
BOTAO_ATIVO = (28, 86, 104)
ZONA_ZERO = 0.04   # início da escala logarítmica: os 4% iniciais do slider valem 0


def texto_ajustado(fonte, conteudo, cor, largura_max):
    """Renderiza o texto e o comprime horizontalmente se não couber (fontes largas)."""
    superficie = fonte.render(conteudo, True, cor)
    if superficie.get_width() > largura_max:
        superficie = pg.transform.smoothscale(superficie, (largura_max, superficie.get_height()))
    return superficie


class Slider:
    ALTURA = 35

    def __init__(self, rotulo, attr, x, y, largura, vmin, vmax, formato, log=False):
        self.rotulo, self.attr, self.formato = rotulo, attr, formato
        self.vmin, self.vmax, self.log = vmin, vmax, log
        self.area = pg.Rect(x, y, largura + 1, self.ALTURA)
        self.trilha = pg.Rect(x, y + 22, largura, 6)
        self.arrastando = False

    def _t_do_valor(self, valor):
        if not self.log:
            t = (valor - self.vmin) / (self.vmax - self.vmin)
        elif valor <= 0:
            t = 0.0
        else:
            s = math.log(valor / self.vmin) / math.log(self.vmax / self.vmin)
            t = ZONA_ZERO + s * (1 - ZONA_ZERO)
        return min(1.0, max(0.0, t))

    def _valor_de_t(self, t):
        t = min(1.0, max(0.0, t))
        if not self.log:
            return self.vmin + t * (self.vmax - self.vmin)
        if t < ZONA_ZERO:
            return 0.0
        s = (t - ZONA_ZERO) / (1 - ZONA_ZERO)
        return self.vmin * (self.vmax / self.vmin) ** s

    def _arrastar_para(self, x, params):
        setattr(params, self.attr, self._valor_de_t((x - self.trilha.x) / self.trilha.w))

    def evento(self, e, params):
        """Retorna True se o evento foi usado pelo slider."""
        if e.type == pg.MOUSEBUTTONDOWN and e.button == 1 and self.area.collidepoint(e.pos):
            self.arrastando = True
            self._arrastar_para(e.pos[0], params)
            return True
        if e.type == pg.MOUSEMOTION and self.arrastando:
            if not e.buttons[0]:          # soltou fora da janela
                self.arrastando = False
                return False
            self._arrastar_para(e.pos[0], params)
            return True
        if e.type == pg.MOUSEBUTTONUP and e.button == 1 and self.arrastando:
            self.arrastando = False
            return True
        return False

    def desenhar(self, tela, fonte, params):
        valor = getattr(params, self.attr)
        txt = fonte.render(self.formato.format(valor), True, DESTAQUE)
        tela.blit(txt, (self.area.right - txt.get_width(), self.area.y))
        tela.blit(texto_ajustado(fonte, self.rotulo, TEXTO, self.area.w - txt.get_width() - 10),
                  (self.area.x, self.area.y))
        cx = self.trilha.x + round(self._t_do_valor(valor) * self.trilha.w)
        pg.draw.rect(tela, TRILHA, self.trilha, border_radius=3)
        pg.draw.rect(tela, DESTAQUE, (self.trilha.x, self.trilha.y, cx - self.trilha.x, self.trilha.h),
                     border_radius=3)
        pg.draw.circle(tela, TEXTO, (cx, self.trilha.centery), 7)


class Seletor:
    """Controle segmentado: um botão por opção. Pede a ação 'attr:valor'."""

    def __init__(self, attr, opcoes, rect):
        self.attr, self.opcoes, self.rect = attr, opcoes, rect
        n = len(opcoes)
        self.rects = [pg.Rect(rect.x + round(i * rect.w / n), rect.y,
                              round((i + 1) * rect.w / n) - round(i * rect.w / n) - 2, rect.h)
                      for i in range(n)]

    def clique(self, pos):
        for r, (_, valor) in zip(self.rects, self.opcoes):
            if r.collidepoint(pos):
                return f"{self.attr}:{valor}"
        return None

    def desenhar(self, tela, fonte, params):
        for r, (rotulo, valor) in zip(self.rects, self.opcoes):
            ativo = getattr(params, self.attr) == valor
            pg.draw.rect(tela, BOTAO_ATIVO if ativo else BOTAO, r, border_radius=4)
            txt = texto_ajustado(fonte, rotulo, TEXTO if ativo else SUAVE, r.w - 6)
            tela.blit(txt, txt.get_rect(center=r.center))


class Botao:
    def __init__(self, rotulo, acao, rect):
        self.rotulo, self.acao, self.rect = rotulo, acao, rect

    def clique(self, pos):
        return self.acao if self.rect.collidepoint(pos) else None

    def desenhar(self, tela, fonte, rotulo=None):
        pg.draw.rect(tela, BOTAO, self.rect, border_radius=4)
        txt = texto_ajustado(fonte, rotulo or self.rotulo, TEXTO, self.rect.w - 8)
        tela.blit(txt, txt.get_rect(center=self.rect.center))


class Menu:
    def __init__(self, params, fonte, fonte_pequena):
        self.params, self.fonte, self.pequena = params, fonte, fonte_pequena
        self.rect = pg.Rect(LARGURA_SIM, 0, LARGURA_MENU, VERTICAL)
        self.secoes = []
        self.sliders = []
        self.seletores = []
        x, largura = self.rect.x + 14, self.rect.w - 28
        y = 15

        def secao(titulo):
            nonlocal y
            self.secoes.append((titulo, x, y))
            y += 20

        def slider(rotulo, attr, minimo, maximo, formato):
            nonlocal y
            self.sliders.append(Slider(rotulo, attr, x, y, largura, minimo, maximo, formato))
            y += Slider.ALTURA

        def seletor(attr, opcoes):
            nonlocal y
            self.seletores.append(Seletor(attr, opcoes, pg.Rect(x, y, largura, 23)))
            y += 27

        secao("PROPRIEDADES")
        slider("Difusão do corante", "D", 0, DIFUSAO_MAXIMA, "{:.5f}")
        slider("Viscosidade cinemática", "nu", 0, VISCOSIDADE_MAXIMA, "{:.5f}")
        slider("Densidade relativa", "rho", 0.5, 3, "{:.2f}")
        slider("Intensidade da pressão", "pressao", 0, 2, "{:.2f}")
        slider("Intensidade do campo", "intensidade", 0, 2, "{:.2f}")
        secao("INTERAÇÃO")
        seletor("modo_mouse", (("Atração / repulsão", "pontos"), ("Direcional", "direcional")))
        seletor("modo_mouse", (("Pressão", "pressao"), ("Inserção de corante", "insercao")))
        slider("Raio de influência", "raio", RAIO_MINIMO, RAIO_MAXIMO, "{:.0f} px")
        slider("Intensidade de inserção", "corante", 0, 2, "{:.2f}")
        secao("VISUALIZAÇÃO")
        seletor("exibicao", (("Corante", "Corante"), ("Vetores", "Vetores"), ("Combinado", "Combinado")))
        seletor("densidade", (("Baixa", 0), ("Média", 1), ("Alta", 2)))
        seletor("escala", (("Escala automática", "auto"), ("Escala fixa", "fixa")))
        secao("CAMPO VETORIAL")
        for i in range(0, len(CAMPOS_BASE), 3):
            seletor("campo", CAMPOS_BASE[i:i+3])
        secao("CONTROLE")
        meio = (largura - 6) // 2
        self.botao_pausa = Botao("Pausar", "pausa", pg.Rect(x, y, meio, 25))
        self.botoes = [self.botao_pausa, Botao("Resetar", "reset", pg.Rect(x + meio + 6, y, meio, 25))]
        self.botoes.append(Botao("Restaurar padrões", "padroes", pg.Rect(x, y + 30, largura, 25)))

    def evento(self, evento):
        """Retorna se o menu consumiu o evento e a ação discreta, se houver."""
        if evento.type in (pg.WINDOWLEAVE, pg.WINDOWFOCUSLOST):
            for slider in self.sliders:
                slider.arrastando = False
            return False, None
        if evento.type not in (pg.MOUSEBUTTONDOWN, pg.MOUSEBUTTONUP, pg.MOUSEMOTION):
            return False, None
        for slider in self.sliders:
            if slider.evento(evento, self.params):
                return True, None
        if not self.rect.collidepoint(evento.pos):
            return False, None
        if evento.type == pg.MOUSEBUTTONDOWN and evento.button == 1:
            for controle in (*self.seletores, *self.botoes):
                acao = controle.clique(evento.pos)
                if acao is not None:
                    return True, acao
        return True, None

    def desenhar(self, tela, pausado):
        pg.draw.rect(tela, FUNDO, self.rect)
        pg.draw.line(tela, BORDA, self.rect.topleft, self.rect.bottomleft)
        for texto, x, y in self.secoes:
            tela.blit(self.pequena.render(texto, True, DESTAQUE), (x, y))
        for seletor in self.seletores:
            seletor.desenhar(tela, self.pequena, self.params)
        for slider in self.sliders:
            slider.desenhar(tela, self.pequena, self.params)
        for botao in self.botoes:
            rotulo = "Retomar" if pausado and botao is self.botao_pausa else None
            botao.desenhar(tela, self.pequena, rotulo)
