"""Menu lateral esquerdo: sliders, seletor e botões que alteram as propriedades do fluido.

Os sliders escrevem direto em Parametros. Seletor e botões não mexem na simulação: pedem uma
ação (texto como 'pausar' ou 'campo:rotacao') que o main executa. O teclado usa o mesmo caminho.
"""

import math

import pygame as pg

from default import LARGURA_MENU, VERTICAL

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
    ALTURA = 40

    def __init__(self, rotulo, attr, x, y, largura, vmin, vmax, formato, log=False):
        self.rotulo, self.attr, self.formato = rotulo, attr, formato
        self.vmin, self.vmax, self.log = vmin, vmax, log
        self.area = pg.Rect(x, y, largura, self.ALTURA)
        self.trilha = pg.Rect(x, y + 25, largura, 6)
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


AJUDA = (
    "Esq: arrasta   Dir: repele",
    "Shift+Esq: vórtice anti-hor.",
    "Shift+Dir: vórtice horário",
    "Roda: raio  C: limpa vórtices",
    "Espaço: pausa   R: reinicia",
    "F1-F3: modo   G: densidade",
    "1-3: campo base",
)


class Menu:
    def __init__(self, params, fonte, fonte_pequena):
        self.params, self.fonte, self.pequena = params, fonte, fonte_pequena
        self.rect = pg.Rect(0, 0, LARGURA_MENU, VERTICAL)
        self._acoes = []
        m = 16
        w = LARGURA_MENU - 2 * m
        self.titulo = ("PROPRIEDADES", m, 14)
        self.secoes = []
        self.sliders = []
        y = 44

        def secao(texto, y):
            self.secoes.append((texto, m, y))
            return y + 22

        def slider(*args, **kw):
            nonlocal y
            self.sliders.append(Slider(args[0], args[1], m, y, w, *args[2:], **kw))
            y += Slider.ALTURA + 4

        y = secao("Campo base", y)
        self.seletor = Seletor("campo", (("Rotação", "rotacao"), ("Horizontal", "horizontal"),
                                         ("Nenhum", "nenhum")), pg.Rect(m, y, w, 28))
        y += 36
        slider("Intensidade base", "intensidade", 0.0, 2.0, "{:.2f}")
        y += 6
        y = secao("Vórtices (Shift + clique)", y)
        slider("Circulação", "gama", 0.05, 1.5, "{:.2f}")
        slider("Núcleo", "nucleo", 0.025, 0.12, "{:.3f}")
        slider("Viscosidade", "nu", 0.0, 0.005, "{:.4f}")
        y += 6
        y = secao("Corante", y)
        slider("Difusão", "D", 1e-5, 1e-2, "{:.1e}", log=True)
        slider("Decaimento", "decaimento", 0.0, 0.5, "{:.2f}")
        slider("Empuxo (+ sobe)", "empuxo", -1.0, 1.0, "{:+.2f}")
        y += 4
        meio = (w - 8) // 2
        self.botoes = [
            Botao("Limpar", "limpar_vortices", pg.Rect(m, y, meio, 30)),
            Botao("Reiniciar", "reiniciar_corante", pg.Rect(m + meio + 8, y, meio, 30)),
        ]
        y += 36
        self.botao_pausa = Botao("Pausar", "pausar", pg.Rect(m, y, w, 30))
        self.botoes.append(self.botao_pausa)
        self.y_ajuda = y + 42

    def pedir(self, acao):
        self._acoes.append(acao)

    def coletar(self):
        acoes, self._acoes = self._acoes, []
        return acoes

    def evento(self, e):
        """Retorna True se o menu usou o evento (a simulação não deve vê-lo)."""
        if e.type in (pg.WINDOWLEAVE, pg.WINDOWFOCUSLOST):
            for s in self.sliders:
                s.arrastando = False
            return False
        if e.type not in (pg.MOUSEBUTTONDOWN, pg.MOUSEBUTTONUP, pg.MOUSEMOTION):
            return False
        if any([s.evento(e, self.params) for s in self.sliders]):
            return True
        if e.type in (pg.MOUSEBUTTONDOWN, pg.MOUSEBUTTONUP) and self.rect.collidepoint(e.pos):
            if e.type == pg.MOUSEBUTTONDOWN and e.button == 1:
                for w in (self.seletor, *self.botoes):
                    acao = w.clique(e.pos)
                    if acao:
                        self.pedir(acao)
            return True
        return False

    def desenhar(self, tela, pausado):
        pg.draw.rect(tela, FUNDO, self.rect)
        pg.draw.line(tela, BORDA, (LARGURA_MENU - 1, 0), (LARGURA_MENU - 1, VERTICAL))
        texto, x, y = self.titulo
        tela.blit(self.fonte.render(texto, True, DESTAQUE), (x, y))
        for texto, x, y in self.secoes:
            tela.blit(self.pequena.render(texto.upper(), True, SUAVE), (x, y))
        self.seletor.desenhar(tela, self.pequena, self.params)
        for s in self.sliders:
            s.desenhar(tela, self.pequena, self.params)
        for b in self.botoes:
            b.desenhar(tela, self.pequena, ("Retomar" if pausado else "Pausar") if b is self.botao_pausa else None)
        for k, linha in enumerate(AJUDA):
            tela.blit(texto_ajustado(self.pequena, linha, SUAVE, LARGURA_MENU - 32), (16, self.y_ajuda + 15 * k))
