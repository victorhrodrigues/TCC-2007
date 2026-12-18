# Hiper-heurística com Q-Learning para o CB-CTT (ITC-2007, Trilha 3)

Código do Trabalho de Conclusão de Curso *Seleção de heurísticas e controle da perturbação via Q-Learning no
problema de geração de horários de disciplinas baseado em currículos (CB-CTT)*, de Victor Henrique Rodrigues
(Ciência da Computação, DCE/CEUNES/UFES, 2026; orientadora: Profa. Dra. Luciana Lee).

A solução é uma hiper-heurística de seleção para a Trilha 3 do ITC-2007. Um núcleo em C++ guarda a grade, garante as
restrições rígidas e calcula o custo oficial; uma camada em Python tem as heurísticas de baixo nível e dois agentes de
Q-Learning, um que escolhe as heurísticas e outro que escolhe a dose de perturbação.

## Arquivos

| Arquivo | O que faz |
|---|---|
| `src/` | Núcleo em C++: leitura da instância, grade, restrições e custo, exposto ao Python pelo pybind11 (módulo `core_otimizador`) |
| `CMakeLists.txt` | Compila o núcleo e grava o `core_otimizador*.pyd` na raiz |
| `q_learning.py` | A hiper-heurística: reparo da viabilidade (Fase 1), heurísticas de otimização (Fase 2), agente de movimento e agente de dose |
| `experimentos.py` | Roda instâncias e sementes, confere cada solução com o validador oficial e grava `execucoes.csv` |
| `analise_final.py` | Comparação com os finalistas: Tabelas 9 e 10 e Figuras 4 a 6 da monografia |
| `comparar_politicas.py` | Política aprendida contra a aleatória: testes de Wilcoxon por instância e Figuras 2 e 3 da monografia |
| `dados/itc2007_track3_resultados.csv` | Resultados oficiais dos finalistas: 10 execuções de cada um nas 21 instâncias |
| `verificar_ambiente.py` | Teste rápido de que o núcleo compilado carrega uma instância |

O arquivo `dados/itc2007_track3_resultados.csv` é o `track3-Results.csv` publicado pelos organizadores do ITC-2007 na
página dos finalistas (`http://www.cs.qub.ac.uk/itc2007/winner/finalorder.htm`). O site saiu do ar; o arquivo foi obtido
de uma cópia arquivada no meu computador.

## Requisitos

- Windows com o [MSYS2](https://www.msys2.org/), ambiente UCRT64: `g++`, `cmake`, `mingw32-make` e `python3`. Os `.bat`
  chamam `C:\msys64\ucrt64\bin\python3.exe`. O núcleo foi compilado com o g++ 15.2.0 e o pybind11 2.11.1, que o CMake
  baixa sozinho.
- Para as análises: Python com `numpy` e `matplotlib` (usado o Python 3.14).
- As 21 instâncias e o validador oficial, que não estão neste repositório. Foram obtidos do repositório da solução
  vencedora, de Tomáš Müller: <https://github.com/tomas-muller/cpsolver-itc2007>.
  - Instâncias em `dados/EarlyDatasets` (comp01 a comp07), `dados/LateDatasets` (comp08 a comp14) e
    `dados/HiddenDatasets` (comp15 a comp21), com o nome `compXX.ctt.txt`.
  - O `experimentos.py` procura o validador em
    `../Solução Tomas Muller/cpsolver-itc2007/doc/validate/Win32/ctt-validator.exe`; outro caminho vai em `--validador`.

## Compilar o núcleo

No terminal UCRT64 do MSYS2, na raiz do projeto:

```sh
cmake -S . -B build -G "MinGW Makefiles"
cmake --build build
```

Depois de mudar um `.cpp` ou `.hpp`, basta `cd build && mingw32-make`.

## Executar

Uma execução (instância, semente e tempo em segundos; 65 s é o limite da competição nesta máquina):

```bat
executar.bat comp05 --seed 1 --tempo 65
executar.bat comp05 --seed 1 --politica aleatoria
```

A rodada final da monografia (10 sementes de 65 s em cada instância, com as duas políticas):

```bat
experimentos.bat --config D --dataset EarlyDatasets --pasta resultados/final_D/EarlyDatasets
experimentos.bat --config D-B --dataset EarlyDatasets --pasta resultados/final_DB/EarlyDatasets -- --politica aleatoria
```

Repita para `LateDatasets` e `HiddenDatasets`. Execuções já gravadas no CSV são puladas, de modo que dá para
interromper e continuar depois.

## Tabelas e figuras

```bat
py analise_final.py --pasta resultados/final_D --config D
py comparar_politicas.py --aprendida resultados/final_D --aleatoria resultados/final_DB
```

As tabelas (LaTeX e Markdown) e as figuras (PNG) vão para `resultados/final_D/analise`. O `analise_final.py` tira o
melhor resultado de cada finalista do CSV oficial e calcula a classificação pelo critério da competição: em cada
instância, todas as execuções são ordenadas pelo custo, e cada solver recebe a média das posições das suas execuções.
Sem as execuções deste trabalho, o cálculo reproduz a classificação publicada (Müller 12,85; Lü e Hao 16,70;
Atsuta 17,60; Geiger 38,18; Clark 42,17).
