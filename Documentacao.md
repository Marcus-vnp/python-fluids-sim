> Os controles vigentes estão em [Modelo final e propriedades físicas](#modelo-final-e-propriedades-físicas). As seções anteriores registram os controles e as medições nas versões em que os recursos foram introduzidos.

## Primeiros Passos 22/10

- Criei a estrutura do projeto
- Criei o loop principal em `main.py`
- Defini constantes RESOLUCAO, FPS, Dx e Dy (Conversao para notacao fisica do mundo real)
- Criei uma grade para simulacao OBS: indexing='ij' convensao para matriz

### Estrutura do Projeto
```
python-fluids-sim/
    | main.py # LOOP PRINCIPAL de EXECUCAO
    | default.py # Configuracoes padroes e Constantes do projeto
    | calcs.py # FUNCOES RESPONSAVEIS POR CALCULAR TRANSFORMACOES NA SIMULACAO
    | render.py # Funcoes responsaveis por desenhar na tela

```

### Loop principal `main.py`
Nesse arquivo contem a importacao das principais bibliotecas usadas `numpy` e `pygame`

Tambem importa os outros arquivos que fazem parte da estrutura do projeto

Faz as declaracoes basicas para criar uma tela no pygame, definindo resolucao e fps

Cria o loop responsavel por rodar todos os eventos do simulador
	Nele ja conta com a verificacao do botao de fechar

### Constantes 
- `HORIZONTAL` Representa a quantidade de pixels na horizontal
- `VERTICAL`   Representa a quantidade de pixels na vertical
- `RESOLUCAO` Uma tupla que representa a resolucao usando a `HORIZONTAL` e a `VERTICAL` como referencia
- `FPS` Defini a taxa de atualizacoes por segundo
- `Dx e Dy` Definem o espacamento entre as celulas da grade

### Funcao que cria a grade `criar_grade`
Utilizando o meshgrid no numpy, cria uma grid com as coordenadas referentes a `HORIZONTAL` e `VERTICAL`
Permite que essa grid sofra alteracoes sem precisar utilizar o `for` para percorrer cada coordenada
Utilizada a indexacao `ij` adequada para matrizes

### Funcao que desenha a grade
`desenhar_grade(tela, X, Y)`
Funcao que desenha linha com os espacamentos corretos, se baseando na grade criada pela funcao criar_grid

tela = superficie que deve ser desenhada
X = array com a posicao x de cada coordenada do grade
Y = array com a posicao y de cada coordenada do grade

## Interação por forças externas

Com o botão esquerdo pressionado, um gesto sobre a mancha acelera o fluido nas proximidades do cursor. O centro do gesto recebe a maior aceleração. As regiões vizinhas respondem com intensidades diferentes, o que permite alongar o corante. Um gesto circular deposita velocidades tangenciais ao longo da trajetória.

![Campo rotacional antes do arraste, durante o arraste e 0,60 segundo após soltar](evidencias/arraste.png)

### Do deslocamento na tela à aceleração

Adotamos um domínio de 1 m × 1 m. O nó `[i, j]` representa a posição física $(iD_x,jD_y)$, com $D_x=1/127$ m e $D_y=1/71$ m. Para um pixel $(p_x,p_y)$, a posição em metros é $x=p_x/1279$ e $y=(719-p_y)/719$. Assim, subir na tela aumenta $y$. O primeiro clique apenas estabelece a posição de partida.

A velocidade média do cursor em um segmento é $\mathbf v_m=\Delta\mathbf x/\Delta t_r$, onde $\Delta t_r$ é medido em segundos **reais**. No ponto de aplicação, $\mathbf a=k\mathbf v_m$, com $k=24$ s real/(s simulado)². Essa é a força por unidade de massa. A norma de $\mathbf a$ é limitada a 48 m/(s simulado)², preservando a direção.

O círculo na tela delimita o alcance completo $R$ em pixels. Como o domínio quadrado é exibido em uma janela retangular, o círculo corresponde a uma elipse no domínio físico, com semieixos $R_x=R/1279$ m e $R_y=R/719$ m. Para um centro $(x_m,y_m)$, usamos

$$
q^2=\left(\frac{X-x_m}{R_x}\right)^2+\left(\frac{Y-y_m}{R_y}\right)^2,
\qquad
w=\max\left(0,\frac{e^{-4{,}5q^2}-e^{-4{,}5}}{1-e^{-4{,}5}}\right).
$$

O alcance equivale a três desvios padrão em cada eixo. Subtrair a cauda e normalizar garante $w=1$ no centro e uma transição contínua até zero no círculo. Nas bordas, apenas a parte da gaussiana dentro do domínio contribui. A velocidade local pode ter componente normal à borda. O gesto não reaparece na borda oposta.

O Pygame pode entregar vários segmentos no mesmo frame. Como o loop mede um intervalo real por frame, aproximamos a velocidade escalar em pixels pelo comprimento total do gesto dividido por esse intervalo. A direção vem de cada trecho e é convertida em metros antes do limite de aceleração. Distribuímos $N$ amostras em pontos médios equidistantes ao longo do caminho. A aceleração de cada célula é a média $\overline{\mathbf a}=\sum_{i=1}^{N}w_i\mathbf a_i/N$. Dividir por $N$ evita que o gesto ganhe intensidade quando o sistema entrega mais eventos para a mesma trajetória. A distância-alvo entre amostras é de até $R/6$. O trabalho por frame tem um teto de 96 amostras e 128 segmentos. Acima desses tetos, perde-se detalhe do gesto.

### Acoplamento à advecção e movimento residual

A perturbação $\mathbf p=(u_p,v_p)$ começa em zero. Durante um frame, aproximamos $\overline{\mathbf a}$ como constante e integramos $d\mathbf p/dt=\overline{\mathbf a}-\lambda\mathbf p$ com $\lambda=3{,}2$ (s simulado)⁻¹. Para o intervalo simulado $h=0{,}375\,\Delta t_r$, a solução é

$$
\mathbf p_{n+1}=e^{-\lambda h}\mathbf p_n+
        \frac{1-e^{-\lambda h}}{\lambda}\overline{\mathbf a}.
$$

O fator que multiplica a aceleração tem unidade de tempo. Com o botão solto ou o cursor parado, resta o decaimento exponencial. A velocidade residual cai à metade em cerca de 0,58 s reais. Limitamos sua norma a 2 m/s simulado. O campo horizontal ou rotacional continua definido pelas funções de `calcs.py`.

Para transportar a concentração $c$, mantemos o campo resultante constante nos subpassos do frame e resolvemos

$$
\mathbf u_{\rm total}=\mathbf u_{\rm base}+\mathbf p_{n+1},\qquad
\frac{\partial c}{\partial t}+\mathbf u_{\rm total}\cdot\nabla c=D\nabla^2c.
$$

O método upwind transporta a concentração já deformada. A difusão explícita ($D=0{,}0005$ m²/s simulado) suaviza os gradientes, e o contorno mantém $c=0$ nos quatro lados. Apenas o comando de restauração recupera a gaussiana inicial. A renderização lê a concentração de todos os nós e amplia a superfície com a paleta original.

### Passo temporal e limitações

Advecção e difusão são operadores explícitos aplicados em sequência. Para a advecção, a soma dos números de Courant **na mesma célula** deve ser no máximo um. Para a difusão, os coeficientes do estêncil devem ser não negativos. Por isso, recalculamos os limites com o campo total a cada atualização

$$
r_a=\max_{i,j}\left(\frac{|u_{ij}|}{D_x}+\frac{|v_{ij}|}{D_y}\right),
\qquad r_d=2D\left(D_x^{-2}+D_y^{-2}\right),
\qquad \Delta t_{\max}=\min\left(0{,}012,\frac{0{,}8}{\max(r_a,r_d)}\right).
$$

Se as duas taxas são zero, vale o teto de 0,012 s. O intervalo $h$ é dividido em passos iguais que respeitam esse limite. O HUD exibe o passo efetivamente usado. O máximo é de 12 subpassos por frame. Nos campos base, a maior taxa advectiva é 127 s⁻¹. Pela desigualdade de Cauchy–Schwarz, a perturbação acrescenta no máximo $2\sqrt{D_x^{-2}+D_y^{-2}}$ s⁻¹. Portanto, 10 subpassos já cobrem os 0,01875 s simulados do maior frame aceito na configuração padrão. Um intervalo real acima de 50 ms descarta o gesto daquele frame e avança até esse teto de tempo. Intervalos nulos ou não finitos são ignorados. A estabilidade permite evoluir o corante sem corrigir concentrações negativas após o cálculo.

O modelo prescreve velocidades e simula o transporte de um escalar. A pressão, a advecção da própria velocidade e a restrição de incompressibilidade ficam fora da modelagem. A concentração pode se alongar ou se concentrar espacialmente, e sua integral pode variar com a divergência do campo e com a perda de corante pelas bordas. Isso limita a interpretação como escoamento real ou como solução de Navier–Stokes.

### Controles e execução

| Controle | Efeito |
| --- | --- |
| Botão esquerdo + arraste | Aplica aceleração ao longo do gesto. A seta indica a direção, e seu comprimento representa a intensidade. |
| Scroll | Altera o raio em passos de 12 px, de 36 a 240 px. O valor inicial é 144 px. |
| Espaço | Congela ou retoma o corante e a perturbação. Um novo clique inicia o próximo gesto. |
| R | Restaura o corante e zera a perturbação no campo selecionado. |
| 1 / 2 | Seleciona o campo horizontal / rotacional e zera a perturbação. A distribuição de corante é preservada na troca. |

Ao sair da janela ou perder o foco, o arraste termina. Um novo clique dentro da janela estabelece outra origem para o gesto.

Na raiz do projeto, com NumPy e Pygame instalados, execute `python main.py`. Para reproduzir as verificações no mesmo ambiente Python, use

```sh
python -m unittest discover -s tests -v
python -m tests.ensaio_continuo
```

A suíte usa o driver SDL `dummy` para exercitar o loop e os eventos. O segundo comando mantém o renderizador, o relógio real e um arraste em forma de oito ativos por cinco minutos, verificando os campos em cada atualização.

### Validação e desempenho observados

Em 26/11/2026, os 17 testes automatizados passaram. No ensaio comparativo de um arraste horizontal de um segundo, a maior diferença de concentração entre a mancha arrastada e o controle foi **0,419 a 60 FPS**, na escala inicial de 0 a 1. Repetindo o mesmo gesto a 30, 60 e 120 FPS, a maior diferença ponto a ponto de concentração em relação ao resultado de 120 FPS foi de aproximadamente 0,023. Os campos continuaram finitos e a difusão e a advecção respeitaram os limites de concentração testados.

| Verificação | Evidência |
| --- | --- |
| Simetria, decaimento espacial, componentes, bordas e coordenadas | Testes do peso nos nós da grade, de ida e volta entre nós e pixels e do sinal para movimentos horizontais, verticais e diagonais. |
| Gestos rápidos, lentos, circulares e vários eventos no mesmo frame | Testes de proporcionalidade, saturação, cobertura da trajetória, invariância à subdivisão e direções tangenciais. |
| Clique, cursor parado, soltura, pausa, perda de foco e saída da janela | Testes do loop Pygame, incluindo eventos de saída e reentrada no mesmo frame e retomada com o botão pressionado. |
| Scroll, R, 1 e 2 | Verificação do raio, da matriz restaurada e do campo total após cada controle. |
| Resultado visual | Inspeção de capturas da janela Wayland, incluindo arraste, soltura, círculo, pausa e troca de campo. Em uma sessão SDL offscreen dirigida por comandos, um segundo arraste em sentido inverso mostrou a resposta ao raio reduzido. Os gestos foram enviados como eventos Pygame. A ergonomia com um mouse físico depende de avaliação presencial. |

As medições foram feitas no Fedora 44 com AMD Ryzen 7 5700U, Python 3.14.10, NumPy 2.5.5, pygame-ce 2.5.8 e SDL 2.32.10. A janela tinha 1280 × 720 pixels e a grade, 128 × 72 nós. Cada medição curta contou 300 frames após aquecimento de 31, com o campo rotacional. Os FPS correspondem ao número de frames do loop dividido pelo tempo de relógio.

| Ambiente e condição | Main (`0c73c0c`) | Com interação implementada |
| --- | ---: | ---: |
| Wayland, limitador de 60 FPS, sem gesto | 59,89 FPS | 62,06 FPS |
| Wayland, limitador de 60 FPS, arraste contínuo | — | 61,89 FPS |
| SDL dummy, limitador de 60 FPS, sem gesto | 61,79 FPS | 61,83 FPS |
| SDL dummy, sem limitador, sem gesto | 66,17 FPS | 627,23 FPS |

O relógio do Pygame opera em milissegundos, de modo que o limitador nominal de 60 permite médias ligeiramente superiores. O ensaio sem limitador usa um intervalo físico de referência de 1/60 s real por frame na versão interativa e mede a capacidade de processamento sem o custo do compositor.

No ensaio contínuo com SDL dummy, o arraste percorreu a janela durante **301,039 s reais**, com **18.631 frames** e média de **61,89 FPS**. A maior norma de perturbação observada foi **1,12267 m/s simulado**. A cada frame foram verificadas a finitude das velocidades e da concentração, a faixa de concentração entre 0 e 1 e a norma máxima da perturbação.

## Visualização do campo vetorial de velocidades

Cada nó da grade tem uma velocidade instantânea $\mathbf V(x,y,t)=(u,v)$, em metros por segundo simulado. A componente $u$ descreve o movimento horizontal e $v$ o vertical. A rapidez é $\sqrt{u^2+v^2}$ e o ângulo físico em relação ao eixo $x$ positivo é $\theta=\operatorname{atan2}(v,u)$. Uma seta aponta na direção em que o campo transporta o corante naquele ponto e instante.

As setas mostram $\mathbf V=\mathbf V_{base}+\mathbf V_{perturbado}$. Em cada atualização, o desenho recebe as mesmas matrizes usadas na advecção. A concentração continua evoluindo quando se observa apenas o campo. Em pausa, é possível alternar a representação para examinar a mesma distribuição de corante e de velocidades.

### Como ler as setas

A origem de cada seta corresponde a um nó amostrado. Para desenhar a ponta, projetamos o deslocamento que a velocidade produziria durante um intervalo gráfico fixo $\tau=0{,}024$ s. Na resolução padrão, os extremos do metro físico ficam separados por 1279 pixels na horizontal e 719 na vertical. O deslocamento projetado é

$$
(\Delta p_x,\Delta p_y)=\tau\left(u\,\frac{\mathrm{TAMANHO\_CELULA\_X}}{D_x},
                                    -v\,\frac{\mathrm{TAMANHO\_CELULA\_Y}}{D_y}\right).
$$

Uma componente $v>0$ aponta para cima. As asas da ponta acompanham a direção **já projetada**. Por exemplo, na densidade média, uma velocidade horizontal de 1 m/s produz cerca de 31 pixels e uma vertical de 1 m/s produz cerca de 17 pixels. Para uma mesma direção, dobrar a rapidez dobra o comprimento até o limite de desenho. A diferença entre os eixos decorre da exibição do domínio quadrado em uma janela retangular.

A escala temporal das setas é independente do passo de integração. Para evitar sobreposição, o comprimento satura no menor valor entre 38 pixels e 85% do menor espaçamento entre amostras na tela. Esse limite afeta apenas a representação gráfica. Rapidezes de até 0,02 m/s ficam ocultas. As setas do campo têm cor ciano fixa e recebem contorno escuro sobre o corante. A seta clara junto ao cursor indica a aceleração aplicada pelo gesto.

| Tecla | O que aparece |
| --- | --- |
| F1 | Corante suavizado, modo inicial. |
| F2 | Campo de velocidades sobre fundo escuro. |
| F3 | Setas sobrepostas ao corante. |
| G | Alterna a densidade média → alta → baixa → média. |

A simulação usa sempre os 128 × 72 nós. O desenho escolhe um nó por bloco, próximo ao centro, em cada direção. Os passos 8, 4 e 2 dão até **144, 576 e 2304 setas** nas densidades baixa, média e alta. O HUD mostra a densidade quando os vetores estão visíveis.

### Demonstrações de Cálculo III

1. Pressione **1** e **F2** para ver um campo constante. As setas horizontais têm o mesmo comprimento. Arraste para cima sobre a mancha em **F3** e observe como a componente vertical local inclina as setas e desvia o corante.
2. Pressione **2**, **R** e **F2**. No campo rotacional, o produto escalar da velocidade com o raio relativo ao centro é zero. As setas são tangentes às circunferências físicas, que aparecem como elipses na janela. Compare a rapidez perto e longe do centro.
3. Em **F3**, faça um gesto circular, solte o botão e pause com **Espaço**. Alterne **F1/F2/F3**. Na equação de transporte, $\mathbf V\cdot\nabla c=u\,\partial_x c+v\,\partial_y c$ é a derivada direcional ao longo do versor da velocidade multiplicada pela rapidez (onde a velocidade é não nula). Uma velocidade tangente a uma curva de nível de $c$ dá contribuição advectiva local zero. Uma velocidade que cruza essa curva transporta concentrações diferentes para o ponto. Retome para observar o amortecimento e a evolução da mancha.

### Capturas da aplicação

As colunas mostram o mesmo campo rotacional antes e durante um arraste. Cada par foi obtido pelo loop Pygame, repetindo a trajetória e o relógio nos três modos.

| Modo | Antes do gesto | Durante o gesto |
| --- | --- | --- |
| F1 | ![Corante](evidencias/f1-campo.png) | ![Corante deformado](evidencias/f1-arraste.png) |
| F2 | ![Campo rotacional](evidencias/f2-campo.png) | ![Campo perturbado pelo mouse](evidencias/f2-arraste.png) |
| F3 | ![Campo sobre o corante](evidencias/f3-campo.png) | ![Setas sobre a mancha deformada](evidencias/f3-arraste.png) |

### Testes e desempenho da visualização

Em 27/11/2026, os 17 testes anteriores e os seis testes da visualização passaram com `.venv/bin/python -m unittest discover -s tests -v`. O mesmo gesto, reproduzido com passos idênticos em F1, F2 e F3, gerou matrizes de velocidade e concentração idênticas, inclusive durante a evolução do corante oculto. A suíte verifica a direção das setas, o fator de escala de cada eixo, o limite de comprimento, a troca de densidade em pausa, o arraste, a soltura e a proteção das matrizes de entrada contra escrita durante o desenho.

Médias em FPS no loop completo, com a grade de 128 × 72 e a janela de 1280 × 720. Cada execução usou o campo rotacional e um arraste contínuo por eventos Pygame. Foram 40 frames de aquecimento e 120 medidos por combinação, sem gravar capturas durante a medição. Na execução sem limitador, o relógio forneceu um intervalo fixo de 1/60 s à simulação. Nas demais, o relógio do Pygame controlou o intervalo real. O equipamento usou Fedora 44, Ryzen 7 5700U, Python 3.14.10, NumPy 2.5.5 e pygame-ce 2.5.8.

| Modo | Densidade | SDL dummy sem limitador | SDL dummy, alvo 60 | Janela Wayland, alvo 60 |
| --- | --- | ---: | ---: | ---: |
| Corante antes da feature (`2459b36`) | — | 509,37 | 62,18 | — |
| F1 Corante | — | 459,39 | 62,33 | 62,14 |
| F2 Vetores | Baixa | 562,50 | 62,11 | 61,98 |
| F2 Vetores | Média | 271,45 | 61,94 | 60,70 |
| F2 Vetores | Alta | 94,50 | 62,08 | 62,05 |
| F3 Combinado | Baixa | 312,66 | 62,03 | 62,15 |
| F3 Combinado | Média | 176,47 | 62,03 | 62,17 |
| F3 Combinado | Alta | 67,04 | 61,95 | 52,19 |

Na densidade padrão, os dois modos com vetores atingiram a meta de 60 FPS na janela gráfica. Em F3 com densidade alta, desenhar até 2304 setas com contorno sobre o corante reduziu a média para 52,19 FPS nessa máquina. As médias são de execuções curtas. Os testes verificaram gestos reproduzíveis e as capturas do renderizador. A avaliação com mouse físico permanece pendente.

## Repulsão radial pelo botão direito

| Controle | Efeito |
| --- | --- |
| Clique direito | Aplica um salto localizado de velocidade, inclusive se a soltura chegar no mesmo frame. |
| Segurar o direito | Mantém uma aceleração repulsiva mesmo com o cursor parado. O círculo ciano indica o alcance. |
| Arrastar com o direito | Leva a região de repulsão pelo caminho do cursor. |
| Arrastar com o esquerdo | Aplica a força direcional em função do movimento. Com os dois botões acionados, as contribuições se somam. |
| Scroll | Ajusta o raio compartilhado de 36 a 240 px, em passos de 12 px. O padrão é 144 px. |
| F1 / F2 / F3 e G | Mostram corante, velocidades ou sobreposição e alternam a densidade visual das setas. |
| Espaço, R e 1 / 2 | Pausam ou retomam, restauram o corante e selecionam o campo base, respectivamente. Cancelam o gesto ativo. |

A soltura interrompe a aceleração radial e deixa a velocidade residual decair. Após pausa, reset, troca de campo, perda de foco ou saída do cursor da janela, um novo pressionamento dentro da área é necessário. Eventos de movimento com o botão ainda segurado não rearmam a interação. O HUD mostra se os botões de interação estão ativos e permite distinguir os estados inativo, direcional, repulsivo e combinado.

### Geometria da força

Para um nó físico $Q=(X,Y)$ e a posição física do cursor $P=(x_m,y_m)$, o vetor posição relativa é $\mathbf r=Q-P$. Na tela, cada metro físico corresponde a uma quantidade diferente de pixels por eixo. Para fazer a influência coincidir com o círculo desenhado, a distância é a norma euclidiana **na tela**, normalizada pelo raio $R$ em pixels. Com $R_x=R/1279$ m e $R_y=R/719$ m, temos

$$
q^2=\left(\frac{X-x_m}{R_x}\right)^2+\left(\frac{Y-y_m}{R_y}\right)^2.
$$

A contribuição física aponta ao longo de $\mathbf r$. Se $f=1/3$ e $\sigma_{\rm ref}=f\max(R_x,R_y)$, a aceleração é

$$
\mathbf a_r=A\frac{\mathbf r}{\sigma_{\rm ref}}
              e^{-q^2/(2f^2)}T(q),
\qquad
T(q)=1-s^2(3-2s),
\qquad
s=\operatorname{clip}\left(\frac{q^2-4/9}{1-4/9},0,1\right).
$$

A aceleração vale zero no centro, onde $\mathbf r=0$, sem dividir pela distância ao centro. Ao longo de cada raio, o módulo cresce como $q\,e^{-q^2/(2f^2)}$ até atingir o pico em $q=f$ e depois decai. O corte começa em $2R/3$ e chega a zero suavemente em $R$, com derivada nula no limite. A simetria circular vale para o campo projetado na tela. Em metros, os contornos de alcance são elipses e a magnitude máxima depende da direção. A contribuição é calculada com NumPy apenas no retângulo que contém o círculo, recortado nas bordas da grade.

### Impulso, aceleração e amortecimento

| Parâmetro | Padrão e efeito |
| --- | --- |
| `INTENSIDADE_REPULSAO` | $A=10$ m/s² simulados. O pico contínuo é de até $10/\sqrt e\approx 6{,}07$ m/s². |
| `IMPULSO_RADIAL_INICIAL` | 1,4 m/s simulados. Usa o mesmo perfil espacial e produz um salto de até $1{,}4/\sqrt e\approx0{,}85$ m/s por clique, antes do amortecimento. |
| `FATOR_SIGMA_RADIAL` | $1/3$ do raio em pixels. Define a escala espacial e, com o valor padrão, a posição do pico. |
| `MAX_IMPULSOS_RADIAIS` | Até oito pressionamentos por frame. Limita o trabalho em lotes de eventos muito grandes. |
| `COR_INTERACAO_RADIAL` | Ciano RGB (75, 229, 245). Marca visualmente o círculo ativo. |

O impulso é aplicado no ponto e com o raio do pressionamento, uma vez por gesto. A aceleração contínua usa o centro atual com o cursor parado. Em movimento, é aproximada pela média de até 96 amostras equidistantes ao longo dos segmentos recebidos naquele frame. A média preserva a escala da aceleração quando o sistema entrega mais eventos. A distância-alvo entre amostras é $R/6$. O limite de 128 segmentos e o teto de amostras reduzem o detalhe em trajetórias excepcionalmente longas dentro de um frame.

Seja $\mathbf J$ o salto total de velocidade devido aos novos cliques, $h$ o intervalo simulado e $\mathbf a=\mathbf a_{\rm direcional}+\mathbf a_r$ a aceleração média composta. O integrador existente calcula

$$
\mathbf p_{n+1}=(\mathbf p_n+\mathbf J)e^{-\lambda h}
              +\mathbf a\frac{1-e^{-\lambda h}}{\lambda},
\qquad \lambda=3{,}2\ (\mathrm{s\ simulados})^{-1}.
$$

O amortecimento é aplicado uma vez. O integrador usa `expm1` para evitar cancelamento numérico perto de zero e, para $\lambda=0$, o fator da aceleração vale $h$. A norma da aceleração combinada é limitada a 48 m/s² e a da velocidade perturbada a 2 m/s. Quadros com intervalos nulos, inválidos ou acima de 50 ms descartam as contribuições radiais daquele frame. Enquanto o botão continuar ativo, a repulsão volta no próximo intervalo válido. Com o campo total, o simulador recalcula o passo adaptativo e aplica as restrições de advecção e difusão descritas anteriormente. O mesmo campo total alimenta as setas em F2 e F3.

### Advecção, divergência e interpretação

A concentração muda pela equação $\partial_t c+\mathbf V\cdot\nabla c=D\nabla^2 c$ na grade original de 128 × 72. A repulsão separa trajetórias próximas do cursor e desloca o corante ao longo delas. A difusão suaviza as transições. No centro da mancha, o transporte pode alargar a região de alta concentração e formar um platô, como nas capturas. Em um ponto deslocado da mancha, pode levar o corante para longe daquela vizinhança. A concentração local depende dos valores que chegam pelas trajetórias e da difusão.

A divergência de $\mathbf V=(u,v)$ mede a expansão local do campo

$$
\nabla\cdot\mathbf V=\frac{\partial u}{\partial x}+\frac{\partial v}{\partial y}.
$$

Perto do cursor, a aceleração radial cresce aproximadamente como uma constante positiva vezes $\mathbf r$. Sua divergência é positiva nessa região, o que pode gerar divergência positiva na velocidade perturbada. O projeto usa um campo prescrito com transporte de um escalar passivo. A forma advectiva e a forma conservativa diferem pelo termo $c\,\nabla\cdot\mathbf V$ e coincidem somente quando esse termo se anula. O modelo admite divergência não nula, não impõe conservação rigorosa de massa, não resolve Navier–Stokes incompressível e o círculo representa alcance de força, sem impor a fronteira impermeável de um obstáculo sólido.

### Experimentos com eventos Pygame

As capturas mostram a saída real do renderizador com o campo rotacional. À esquerda e no centro da mancha, clique ou segure o botão direito e compare com o estado inicial. Use F2 para observar as velocidades e F3 para acompanhar a mancha. O teste visual usou eventos reproduzíveis com intervalo real de referência de 1/60 s. A avaliação com mouse físico permanece pendente.

![Mancha antes do clique, após um clique no mesmo frame, durante a repulsão estática e após soltar](evidencias/repulsao-estatica.png)

![Comparação dos raios 36, 144 e 240 px, repulsão em movimento e interação com os dois botões antes e após soltar](evidencias/repulsao-comparacao.png)

| Experimento | Resultado observado |
| --- | --- |
| Clique e soltura no mesmo frame | Pico perturbado de 0,829 m/s. Após 0,5 s reais, a diferença máxima de concentração para o controle sem interação foi 0,236. |
| Segurar no centro com raio de 144 px | A diferença máxima para o controle foi 0,326 em 0,5 s, 0,393 em 1 s e 0,424 no último frame pressionado. |
| Raios de 36, 144 e 240 px | A extensão da deformação aumentou com o raio. Os picos perturbados no último frame pressionado foram de 1,593, 1,759 e 1,762 m/s. |
| Repulsão em movimento | As setas em F2 responderam ao gesto ao longo da trajetória. O pico no último frame pressionado foi 0,602 m/s. |
| Soltura | No ensaio estático de 144 px, o pico caiu de 1,759 para 0,928 m/s em cerca de 0,53 s reais. A mancha continuou deformada em relação ao controle. |
| Dois botões | Em F3, o HUD exibiu “Combinado” e os vetores desviaram junto com a mancha. O pico no último frame pressionado foi 1,049 m/s. |

### Testes e desempenho da repulsão

A base `fb7c7ab` passou nos 23 testes anteriores. A branch com repulsão passou em 34 testes. Os novos casos verificam o perfil, a trajetória, a superposição, o clique dentro de um frame, a interrupção e o amortecimento. A repulsão estática durante 1 s real produz o mesmo campo final a 25, 50 e 100 FPS, dentro da tolerância de $10^{-12}$, com diferenças de discretização na concentração. O quadro do clique também foi reproduzido a partir da concentração anterior e do campo total observado, usando apenas o solver original.

As médias abaixo foram medidas em Fedora 44, Ryzen 7 5700U, Python 3.14.10, NumPy 2.5.5 e pygame-ce 2.5.8, com o driver SDL `dummy`, janela de 1280 × 720 e densidade média nos modos vetoriais. Cada combinação usou o relógio real do Pygame com alvo de 60 FPS, 25 quadros de aquecimento e 120 quadros medidos. Antes e depois usaram o mesmo roteiro para repouso e arraste direcional. Os resultados incluem o limitador de FPS e medem o loop sem compositor gráfico.

| Interação, raio de 144 px | F1 antes | F1 depois | F2 antes | F2 depois | F3 antes | F3 depois |
| --- | ---: | ---: | ---: | ---: | ---: | ---: |
| Inativa | 61,10 | 61,12 | 61,35 | 61,14 | 61,19 | 61,27 |
| Direcional | 61,31 | 61,41 | 60,91 | 61,37 | 61,25 | 61,23 |
| Repulsiva, cursor parado | — | 61,24 | — | 61,33 | — | 61,31 |
| Repulsiva em movimento | — | 61,29 | — | 60,89 | — | 61,36 |
| Dois botões em movimento | — | 61,29 | — | 61,24 | — | 61,25 |

No modo F3 com os dois botões, as médias foram 60,90 FPS para 36 px e 61,24 FPS para 240 px. A dispersão entre medições curtas reflete também a precisão do relógio e o escalonamento do sistema. O maior custo do perfil radial ocorre quando um raio grande se combina com muitos centros interpolados no mesmo frame.

O ensaio prolongado alternou clique rápido, repulsão estática, repulsão em movimento, gesto combinado e arraste direcional, percorrendo os três modos e raios. Foram **18.627 frames em 301,027 s**, com média de **61,88 FPS**. O pico de velocidade perturbada foi de **2,000000 m/s simulado** e o pico do campo total foi de **2,557592 m/s simulado**. A concentração ficou entre **0 e 0,998383**. Em cada frame, o ensaio conferiu finitude, dimensões da grade, limite de perturbação e passo adaptativo.

Para repetir os testes e o ensaio com NumPy e Pygame instalados, execute na raiz

```sh
python -m unittest discover -s tests -v
python -m tests.ensaio_radial
```

## Modelo final e propriedades físicas

O painel lateral é a interface principal. Na janela de 1280 × 720 pixels, os 1000 × 720 à esquerda representam todo o domínio físico $[0,1]^2$ m². Os 280 pixels à direita contêm os controles. A grade permanece em 128 × 72 nós, com $D_x=1/127$ m e $D_y=1/71$ m. O cursor e as setas usam a transformação $x=p_x/999$, $y=(719-p_y)/719$. O alcance circular em pixels corresponde a uma região elíptica em metros.

| Controle | Intervalo e padrão | Efeito |
| --- | --- | --- |
| Difusão $D$ | 0 a 0,005 m²/s, padrão 0,0005 | Espalha gradientes de concentração. |
| Viscosidade cinemática $\nu$ | 0 a 0,005 m²/s, padrão 0 | Espalha e suaviza a perturbação de velocidade. |
| Densidade relativa $\rho$ | 0,5 a 3, padrão 1 | Divide a aceleração total e cada salto instantâneo de velocidade uma vez. |
| Intensidade da pressão | 0 a 2, padrão 1 | Multiplica a força derivada da pressão acumulada. |
| Intensidade do campo $\alpha$ | 0 a 2, padrão 1 | Escala o campo base usado pelo solver e pelas setas. |
| Raio | 36 a 240 px, padrão 144 | Limita o suporte espacial. O scroll ajusta em 12 px sobre o domínio. |
| Intensidade de inserção | 0 a 2, padrão 1 | Multiplica a dose inicial e a taxa contínua de corante. |
| Escala de cor | Automática ou fixa, padrão automática | A fixa usa $c=1$ como referência. Valores a partir de 1 atingem o amarelo máximo. |

O botão esquerdo segue a opção do painel. Em **Atração / repulsão**, ele expele o fluido. Em **Direcional**, aplica força durante o arraste. Em **Pressão** e **Inserção de corante**, aplica uma dose no clique e uma contribuição por segundo simulado enquanto pressionado. O direito atrai nos quatro modos. Entrar no painel ou sair do domínio cancela o gesto, assim como perder o foco. É necessário pressionar novamente para continuar. Ao pausar, o estado físico fica congelado. **Resetar** restaura a mancha e limpa perturbação e pressão. **Restaurar padrões** recupera valores e seleções iniciais, zera as forças e preserva a concentração.

### Advecção, fonte e perturbação

$$
\partial_t c+\mathbf V\cdot\nabla c=D\nabla^2c+S,
\qquad
\partial_t\mathbf p=\frac{\mathbf f_{\rm mouse}-\nabla P}{\rho}+\nu\nabla^2\mathbf p-\lambda\mathbf p,
\qquad
\mathbf V=\alpha\mathbf V_{\rm base}+\mathbf p.
$$

A advecção usa diferenças a montante (upwind) e o corante difunde por diferenças finitas centradas. O gradiente contém as derivadas em $x$ e $y$. O Laplaciano soma as segundas derivadas, aproximadas por $(f_{i+1,j}-2f_{i,j}+f_{i-1,j})/D_x^2$ e pela expressão equivalente em $y$. Para a viscosidade, as duas componentes difundem separadamente com fluxo normal nulo nas quatro bordas. Com $\nu=0$, essa etapa é omitida. A concentração tem valor prescrito igual a zero na borda.

A densidade é uniforme e relativa ao valor de referência. Os ganhos do mouse medem aceleração e salto de velocidade para $\rho=1$. A pressão armazenada é adimensional. Um fator de 25 m²/s² converte o gradiente da pressão relativa em aceleração antes da divisão por densidade. O gradiente usa diferenças centrais no interior e unilaterais nas extremidades. A pressão cresce por dose de 0,8 no clique e por 3 unidades por segundo simulado enquanto o botão está pressionado, com teto de 4 e decaimento exponencial de 2,5 s⁻¹ simulados. Ao soltar, as doses cessam e o gradiente residual decai junto com a pressão.

A fonte $S$ usa uma gaussiana com corte suave no raio. Sua dose inicial é 0,25 e a taxa de referência é 1,5 unidades de concentração por segundo simulado. A trajetória é amostrada pelo comprimento e as contribuições contínuas são divididas pelo número de amostras. A fonte é limitada a concentração 3. A independência em relação ao FPS é aproximada para fontes móveis e para a pressão, pois o cálculo usa valores médios por quadro e operadores sequenciais.

O integrador exponencial aplica a força e o amortecimento $\lambda=3,2$ s⁻¹ simulados uma vez. A norma da aceleração composta é limitada a 48 m/s² simulados após dividir por $\rho$, e a da perturbação é limitada a 2 m/s. A difusão viscosa usa combinações convexas dos vizinhos e preserva esse limite. O mesmo campo total é usado pelo corante e pelas setas.

A advecção verifica $\max(|u|/D_x+|v|/D_y)$. As duas difusões verificam $2D(D_x^{-2}+D_y^{-2})$ e $2\nu(D_x^{-2}+D_y^{-2})$, respectivamente, com fator de segurança de 0,8. Cada operador explícito divide seu intervalo em subpassos que o cobrem integralmente. O teto de 16 subpassos cobre a faixa dos controles. Em um quadro com mais de 50 ms reais, a aplicação limita o intervalo e sinaliza o corte no HUD. Configurações fora da faixa que excedam o orçamento são sinalizadas pelo integrador.

### Campos base

Use $x'=x-0,5$ e $y'=y-0,5$. Os coeficientes de referência valem numericamente 1, em m/s para campos uniformes e s⁻¹ para campos lineares.

| Campo | Vetor $(u,v)$ |
| --- | --- |
| Nulo | $(0,0)$ |
| Horizontal | $(1,0)$ |
| Vertical | $(0,1)$ |
| Horário | $(y',-x')$ |
| Anti-horário | $(-y',x')$ |
| Expulsivo | $(x',y')$ |
| Atrativo | $(-x',-y')$ |
| Cisalhamento | $(y',0)$ |
| Sela | $(x',-y')$ |

Para isolar a difusão, escolha **Nulo** e compare $D=0$ com o máximo. Para comparar densidades e viscosidades, mantenha o mesmo campo e clique no mesmo ponto. Para relacionar gradiente e movimento, escolha **Pressão** e **Combinado** e segure o botão esquerdo. Para acompanhar a advecção de uma fonte, use **Inserção de corante** com o campo horizontal.

O modelo usa um campo prescrito com perturbações aditivas. A pressão é imposta externamente e alguns campos têm divergência diferente de zero. O solver não impõe incompressibilidade, conservação rigorosa de massa ou a dinâmica completa de Navier–Stokes. O módulo experimental `vortices.py` permanece fora da execução e depende de interfaces ausentes na versão atual.

### Comparações visuais

Cada par usa o mesmo estado inicial e a mesma sequência de eventos, variando somente a propriedade indicada. As imagens foram capturadas na saída do Pygame com SDL dummy. O corante usa escala fixa.

- [Difusão, viscosidade e densidade](evidencias/propriedades-transporte.png)
- [Pressão, velocidade base e inserção de corante](evidencias/propriedades-interacao.png)
- [Painel e inserção de corante em resolução original](evidencias/painel-propriedades.png)

No campo nulo, o pico de concentração caiu de 0,999 para 0,665 com o aumento de $D$ após 181 quadros. A viscosidade máxima baixou o pico da velocidade de 0,551 para 0,259 m/s, enquanto a região acima de 0,1 m/s passou de 488 a 532 nós. Para o mesmo gesto, a densidade de 3,0 produziu pico de 0,248 m/s e a densidade de 0,5 produziu 1,486 m/s.

### Testes e desempenho da versão final

A `main` de referência (`48b09f3`) executou 34 testes com 14 falhas de integração. A versão final executou 45 testes com sucesso. Os eventos agora acionam os controles do menu. As verificações cobrem, entre outros casos, pressão sem conexão entre bordas, viscosidade zero, propagação viscosa, densidade aplicada a impulsos e forças, fonte estática a 25/50/100 FPS, e o mesmo campo passado ao solver e ao desenho.

Medições de 300 quadros após 30 de aquecimento, em janela nominal de 1280 × 720, modo Combinado, densidade visual média, driver SDL dummy e Python 3.14 com pygame-ce 2.5.8. As medições limitadas usam o alvo de 60 FPS. As sem limitador usam intervalo fixo equivalente a 60 Hz para medir capacidade do loop, sem compositor.

| Cenário | Main em FPS | Final em FPS | p95 do tempo de quadro antes/depois |
| --- | ---: | ---: | ---: |
| Repouso com limitador | 61,93 | 62,03 | 16,81 / 16,81 ms |
| Arraste repulsivo com limitador | 61,75 | 61,91 | 17,03 / 16,88 ms |
| Repouso sem limitador | 235,23 | 216,01 | 4,55 / 4,86 ms |
| Arraste repulsivo sem limitador | 219,85 | 208,07 | 4,97 / 5,17 ms |

O ensaio `python -m tests.ensaio_propriedades` percorreu os quatro modos de interação, três visualizações, nove campos e extremos dos sliders. Foram **18.618 quadros em 301,040 s**, com média de **61,85 FPS**, pico de concentração **2,026715** e pico de velocidade total **2,502243 m/s simulados**. Cada quadro foi verificado quanto à finitude, à faixa de concentração, ao formato da grade e ao limite temporal de estabilidade do transporte. A avaliação usou entrada sintética e SDL dummy. O desempenho com compositor e a ergonomia com mouse físico permanecem sem medição nesta versão.
