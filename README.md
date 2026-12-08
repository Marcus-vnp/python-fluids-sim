# Simulador 2D de fluidos

## Criadores

Marcus Vinicius (Marcus-vnp)
Vinicius Tacaná (vinytacana)

Projeto de Cálculo III que mostra o transporte de um corante por um campo vetorial. O menu lateral permite alterar o campo e as propriedades físicas durante a simulação.

## Executar

```sh
python3 -m venv .venv
.venv/bin/python -m pip install numpy pygame
.venv/bin/python main.py
```

Em **Interação**, selecione o efeito do botão esquerdo. **Atração / repulsão** repele, **Direcional** empurra durante o arraste, **Pressão** deposita pressão e **Inserção de corante** adiciona concentração. O botão direito atrai em todos os modos. Ajuste o raio pelo slider ou pelo scroll sobre o domínio.

Em **Visualização**, escolha corante, setas ou sobreposição. A escala fixa usa a mesma referência de concentração em todos os quadros. Em **Campo vetorial**, escolha um dos nove campos. O painel também permite pausar, resetar a simulação e restaurar os parâmetros padrão.

```sh
.venv/bin/python -m unittest discover -s tests -v
.venv/bin/python -m tests.ensaio_propriedades
```

O ensaio usa eventos Pygame e dura pouco mais de cinco minutos. As equações, condições de contorno, limites físicos e comparações estão na [documentação acadêmica](Documentacao.md).
