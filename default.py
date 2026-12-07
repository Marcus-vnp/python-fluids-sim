# Configuracoes padroes e Constantes do projeto

HORIZONTAL = 1280
VERTICAL   = 720
RESOLUCAO  = (HORIZONTAL, VERTICAL)
LARGURA_MENU = 280  # painel lateral de opções (lado direito)
LARGURA_SIM = HORIZONTAL - LARGURA_MENU
FPS = 60


Nx, Ny = 128, 72           # número de células
LARGURA_FISICA = 1.0
ALTURA_FISICA  = 1.0
Dx = LARGURA_FISICA / (Nx - 1)
Dy = ALTURA_FISICA  / (Ny - 1)

TAMANHO_CELULA_X = (LARGURA_SIM - 1) / (Nx - 1)
TAMANHO_CELULA_Y = (VERTICAL - 1) / (Ny - 1)

# O domínio físico usa metros. O tempo simulado avança em s por s real.
DIFUSAO = 0.0005
ESCALA_TEMPO = 0.375
DT_MAXIMO = 0.012
INTERVALO_REAL_MAXIMO = 0.05
MAX_SUBPASSOS = 16

# O raio em pixels mede o suporte completo da gaussiana (três sigmas).
RAIO_INICIAL = 144
RAIO_MINIMO = 36
RAIO_MAXIMO = 240
PASSO_RAIO = 12
GANHO_MOUSE = 24.0        # s real / (s simulado)²
ACELERACAO_MAXIMA = 48.0  # m / (s simulado)²
PERTURBACAO_MAXIMA = 2.0  # m / s simulado
AMORTECIMENTO = 3.2       # 1 / s simulado
MAX_SEGMENTOS = 128
MAX_AMOSTRAS = 96

# Visualização do campo de velocidades
MODO_INICIAL = "Corante"
DENSIDADES = (("Baixa", 8), ("Média", 4), ("Alta", 2))
DENSIDADE_INICIAL = 1
TEMPO_VISUAL = 0.024       # segundos simulados representados por uma seta
COMPRIMENTO_MAXIMO = 38.0  # pixels
FRACAO_ESPACAMENTO = 0.85
VELOCIDADE_MINIMA = 0.02   # m/s simulado
COR_VETOR = (111, 224, 247)
COR_CONTORNO_VETOR = (13, 49, 63)
FUNDO_VETORES = (8, 16, 22)

# Repulsão pelo botão direito. Os coeficientes referem-se ao eixo físico mais longo.
INTENSIDADE_REPULSAO = 10.0     # m / (s simulado)²
IMPULSO_RADIAL_INICIAL = 1.4    # m / s simulado
FATOR_SIGMA_RADIAL = 1 / 3      # sigma em relação ao raio do círculo na tela
MAX_IMPULSOS_RADIAIS = 8        # por frame
COR_INTERACAO_RADIAL = (75, 229, 245)

# Pontos de pressão (modo P). A pressão é um campo escalar que empurra o
# fluido para fora via gradiente e decai exponencialmente com o tempo.
MAGNITUDE_PRESSAO = 0.8     # adicionado ao campo a cada clique
TAXA_PRESSAO = 3.0          # magnitude/s enquanto o botão fica pressionado
PRESSAO_MAXIMA = 4.0        # teto do campo escalar
FORCA_PRESSAO = 25.0        # m / (s simulado)² por unidade de gradiente
DECAIMENTO_PRESSAO = 2.5    # 1 / s simulado

DIFUSAO_MAXIMA = 0.005
VISCOSIDADE_MAXIMA = 0.005
DENSIDADE_RELATIVA = 1.0
INTENSIDADE_BASE = 1.0
INTENSIDADE_PRESSAO = 1.0
INTENSIDADE_CORANTE = 1.0
DOSE_CORANTE = 0.25          # concentração por clique, antes do multiplicador
TAXA_CORANTE = 1.5           # concentração por segundo simulado
CONCENTRACAO_FONTE_MAXIMA = 3.0
REFERENCIA_CORANTE = 1.0
