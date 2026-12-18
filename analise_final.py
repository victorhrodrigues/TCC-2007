"""
Análise da rodada final (etapa 5): 21 instâncias, seeds 1-10, 65 s por execução.

Lê os CSVs gravados pelo experimentos.py (uma pasta por dataset), compara com os resultados oficiais dos
finalistas (dados/itc2007_track3_resultados.csv) e gera tabelas (CSV, Markdown e LaTeX) e gráficos (PNG)
em <pasta>/analise.

Uso (precisa de numpy e matplotlib; o Python do MSYS2 não tem, use o C:\\Python314):
    py analise_final.py                                   # padrão: resultados/final_D, configuração D
    py analise_final.py --pasta resultados/final_D --config D
"""
import argparse
import csv
import glob
import os
import statistics

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np

INSTANCIAS = [f"comp{i:02d}" for i in range(1, 22)]

# Resultados oficiais da Trilha 3, publicados pelos organizadores do ITC-2007: as 10 execuções de cada finalista
# em cada instância (arquivo track3-Results.csv da página dos finalistas,
# http://www.cs.qub.ac.uk/itc2007/winner/finalorder.htm, hoje só no Web Archive).
CSV_FINALISTAS = os.path.join("dados", "itc2007_track3_resultados.csv")
NOMES_CSV = {"Muller": "Müller", "LuHao": "Lü e Hao", "Atzuna": "Atsuta", "Geiger": "Geiger", "Clark": "Clark"}
ORDEM_FINALISTAS = ["Müller", "Lü e Hao", "Atsuta", "Geiger", "Clark"]  # ordem da classificação final

# Tabela 4 de Müller (2008), parte de baixo: melhor resultado de cada finalista e média das posições na competição.
# Só para conferência: o CSV oficial bate com ela em tudo, menos no Geiger na comp13 (622 na tabela, 98 no CSV).
TABELA4_MULLER = {
    "Müller":   [5, 51, 84, 37, 330, 48, 20, 41, 109, 16, 0, 333, 66, 59, 84, 34, 83, 83, 62, 27, 103],
    "Lü e Hao": [5, 55, 71, 43, 309, 53, 28, 49, 105, 21, 0, 343, 73, 57, 71, 39, 91, 69, 65, 47, 106],
    "Atsuta":   [5, 50, 82, 35, 312, 69, 42, 40, 110, 27, 0, 351, 68, 59, 82, 40, 102, 68, 75, 61, 123],
    "Geiger":   [5, 111, 128, 72, 410, 100, 57, 77, 150, 71, 0, 442, 622, 90, 128, 81, 124, 116, 107, 88, 174],
    "Clark":    [10, 111, 119, 72, 426, 130, 110, 83, 139, 85, 3, 408, 113, 84, 119, 84, 152, 110, 111, 144, 169],
}
RANK_COMPETICAO = {"Müller": 12.9, "Lü e Hao": 16.7, "Atsuta": 17.6, "Geiger": 38.2, "Clark": 42.2}

# Tabela 4 de Müller (2008), parte de cima: resultados submetidos por ele, comp01-14, por restrição (com peso)
MULLER_SUBMETIDO = {
    "rc": [4, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0],
    "md": [0, 15, 10, 5, 180, 15, 0, 5, 35, 5, 0, 255, 10, 5],
    "cc": [0, 28, 62, 30, 114, 26, 14, 34, 68, 4, 0, 76, 56, 48],
    "rs": [1, 0, 0, 0, 4, 0, 0, 0, 0, 0, 0, 0, 0, 0],
}
RESTRICOES = [("rc", "S1 capacidade"), ("rs", "S2 estabilidade de sala"),
              ("md", "S3 dias mínimos"), ("cc", "S4 compactação")]

# Paleta (skill dataviz, instância de referência, modo claro; 4 slots validados no adjacente)
COR = {"nosso": "#2a78d6", "muller": "#eb6834", "s1": "#2a78d6", "s2": "#eb6834", "s3": "#1baf7a", "s4": "#eda100",
       "faixa": "#c3c2b7", "tinta": "#0b0b0b", "tinta2": "#52514e", "eixo": "#898781", "grade": "#e1e0d9",
       "fundo": "#fcfcfb"}


def ler_execucoes(pasta, config):
    linhas = []
    for arquivo in glob.glob(os.path.join(pasta, "*", "execucoes.csv")):
        with open(arquivo, newline="", encoding="utf-8") as f:
            linhas += [l for l in csv.DictReader(f) if l["configuracao"] == config and float(l["tempo_limite"]) == 65]
    por_inst = {}
    for l in linhas:
        por_inst.setdefault(l["instancia"], []).append(l)
    return por_inst


def ler_finalistas(caminho):
    """ {finalista: {instância: [custos das 10 execuções]}} a partir do CSV oficial """
    execs = {n: {i: [] for i in INSTANCIAS} for n in ORDEM_FINALISTAS}
    with open(caminho, newline="", encoding="utf-8") as f:
        for l in csv.DictReader(f):
            nome = NOMES_CSV.get(l["Competitor"])
            if nome and l["Instance"] in INSTANCIAS:
                execs[nome][l["Instance"]].append(int(l["Score"]))
    return execs


def ranks_competicao(execucoes):
    """ Critério da competição: em cada instância, todas as execuções de todos os solvers são ordenadas pelo
    custo (1 = menor; empates recebem a média das posições empatadas); cada solver recebe a média das posições
    das suas execuções, e a classificação usa a média dessas médias nas 21 instâncias.
    execucoes: {solver: {instância: [custos]}} """
    nomes = list(execucoes)
    soma = {n: 0.0 for n in nomes}
    for i in INSTANCIAS:
        vals = sorted((v, n) for n in nomes for v in execucoes[n][i])
        posicoes = {n: [] for n in nomes}
        pos = 0
        while pos < len(vals):
            fim = pos
            while fim + 1 < len(vals) and vals[fim + 1][0] == vals[pos][0]:
                fim += 1
            rank = (pos + fim) / 2 + 1
            for k in range(pos, fim + 1):
                posicoes[vals[k][1]].append(rank)
            pos = fim + 1
        for n in nomes:
            soma[n] += statistics.mean(posicoes[n])
    return {n: soma[n] / len(INSTANCIAS) for n in nomes}


def br(x, casas):
    """ Número no formato brasileiro (vírgula decimal, ponto nos milhares) """
    return f"{x:,.{casas}f}".replace(",", "X").replace(".", ",").replace("X", ".")


def estilo(ax):
    ax.set_facecolor(COR["fundo"])
    for lado in ("top", "right"):
        ax.spines[lado].set_visible(False)
    for lado in ("left", "bottom"):
        ax.spines[lado].set_color(COR["eixo"])
        ax.spines[lado].set_linewidth(0.8)
    ax.tick_params(colors=COR["tinta2"], labelsize=8)
    ax.grid(axis="y", color=COR["grade"], linewidth=0.8)
    ax.set_axisbelow(True)


def main():
    p = argparse.ArgumentParser()
    p.add_argument("--pasta", default=os.path.join("resultados", "final_D"))
    p.add_argument("--config", default="D")
    p.add_argument("--finalistas", default=CSV_FINALISTAS, help="CSV oficial com as execuções dos finalistas")
    args = p.parse_args()
    saida = os.path.join(args.pasta, "analise")
    os.makedirs(saida, exist_ok=True)

    # Finalistas: o melhor de 10 de cada um sai do CSV oficial; a Tabela 4 de Müller (2008) fica só para conferir
    execs_finalistas = ler_finalistas(args.finalistas)
    FINALISTAS = {n: [min(execs_finalistas[n][i]) for i in INSTANCIAS] for n in ORDEM_FINALISTAS}
    for n in ORDEM_FINALISTAS:
        for k, i in enumerate(INSTANCIAS):
            if FINALISTAS[n][k] != TABELA4_MULLER[n][k]:
                print(f"Conferência com a Tabela 4 de Müller (2008): {n} na {i} = {FINALISTAS[n][k]} no CSV oficial "
                      f"e {TABELA4_MULLER[n][k]} na tabela; execuções: {sorted(execs_finalistas[n][i])}")

    dados = ler_execucoes(args.pasta, args.config)
    faltam = [i for i in INSTANCIAS if len(dados.get(i, [])) < 10]
    if faltam:
        print(f"AVISO: instâncias incompletas (menos de 10 execuções): {faltam}")
    inst = [i for i in INSTANCIAS if dados.get(i)]
    idx = [INSTANCIAS.index(i) for i in inst]

    # ---------- 1. Estatísticas por instância ----------
    linhas = []
    for i, k in zip(inst, idx):
        execs = dados[i]
        viaveis = [e for e in execs if e["violacoes_hard"] == "0"]
        custos = [int(e["custo"]) for e in viaveis]
        melhor_exec = min(viaveis, key=lambda e: int(e["custo"])) if viaveis else None
        linha = {
            "instancia": i, "execucoes": len(execs), "viaveis": len(viaveis),
            "melhor": min(custos) if custos else None,
            "media": statistics.mean(custos) if custos else None,
            "desvio": statistics.stdev(custos) if len(custos) > 1 else None,
            "mediana": statistics.median(custos) if custos else None,
            "pior": max(custos) if custos else None,
            "muller": FINALISTAS["Müller"][k],
            "melhor_finalista": min(v[k] for v in FINALISTAS.values()),
            "pior_finalista": max(v[k] for v in FINALISTAS.values()),
            "tempo_melhor_medio": statistics.mean(float(e["tempo_melhor"]) for e in viaveis) if viaveis else None,
            "iteracoes_media": statistics.mean(int(e["iteracoes"]) for e in execs),
            "tempo_viavel_max": max(float(e["tempo_viavel"]) for e in viaveis if e["tempo_viavel"]) if viaveis else None,
        }
        for r, _ in RESTRICOES:  # custo médio por restrição (com peso) nas execuções viáveis
            linha[f"{r}_media"] = statistics.mean(int(e[r]) for e in viaveis) if viaveis else None
            linha[f"{r}_melhor"] = int(melhor_exec[r]) if melhor_exec else None
        linhas.append(linha)

    with open(os.path.join(saida, "por_instancia.csv"), "w", newline="", encoding="utf-8") as f:
        w = csv.DictWriter(f, list(linhas[0]))
        w.writeheader()
        w.writerows(linhas)

    # ---------- 2. Classificação pelo critério da competição (todas as execuções) ----------
    completos = len(inst) == 21 and all(l["viaveis"] == 10 for l in linhas)
    ranks_sem = ranks_competicao(execs_finalistas)  # deve reproduzir a média publicada pela competição
    ranks_com = None
    if completos:
        com = dict(execs_finalistas)
        com["Este trabalho"] = {i: [int(e["custo"]) for e in dados[i] if e["violacoes_hard"] == "0"] for i in inst}
        ranks_com = ranks_competicao(com)
    else:
        print("AVISO: a classificação com este trabalho exige 10 execuções viáveis em cada uma das 21 instâncias")

    # ---------- 3. Relatório em Markdown ----------
    total_exec = sum(l["execucoes"] for l in linhas)
    total_viav = sum(l["viaveis"] for l in linhas)
    md = ["# Rodada final — configuração " + args.config, "",
          f"- execuções: {total_exec} ({len(inst)} instâncias); viáveis: {total_viav}",
          f"- iterações por execução (média por instância): de {min(l['iteracoes_media'] for l in linhas):,.0f} "
          f"a {max(l['iteracoes_media'] for l in linhas):,.0f}", "",
          "## Por instância (melhor e média de 10 execuções, contra os finalistas)", "",
          "| Inst. | Viáveis | Melhor | Média ± desvio | Pior | Müller | Melhor finalista | Melhor ÷ Müller |",
          "|---|---|---|---|---|---|---|---|"]
    for l in linhas:
        razao = f"{l['melhor'] / l['muller']:.1f}×" if l["muller"] else "—"
        md.append(f"| {l['instancia']} | {l['viaveis']}/{l['execucoes']} | {l['melhor']} | "
                  f"{l['media']:.1f} ± {l['desvio'] or 0:.1f} | {l['pior']} | {l['muller']} | "
                  f"{l['melhor_finalista']} | {razao} |")
    soma_melhor = sum(l["melhor"] for l in linhas)
    soma_muller = sum(l["muller"] for l in linhas)
    md += ["", f"Soma dos melhores: {soma_melhor} contra {soma_muller} do Müller "
               f"({soma_melhor / soma_muller:.2f}×).", ""]
    md += ["## Média das posições pelo critério da competição", "",
           "Em cada instância, todas as execuções são ordenadas pelo custo (empates: média das posições); cada solver "
           "recebe a média das posições das suas execuções, e a tabela mostra a média nas 21 instâncias. Sem este "
           "trabalho são 50 execuções por instância; com ele, 60.", "",
           "| Solver | Sem este trabalho | Com este trabalho | Publicado pela competição |", "|---|---|---|---|"]
    for n in ORDEM_FINALISTAS + (["Este trabalho"] if ranks_com else []):
        sem = f"{ranks_sem[n]:.2f}" if n in ranks_sem else "—"
        com_ = f"{ranks_com[n]:.2f}" if ranks_com else "—"
        md.append(f"| {n} | {sem} | {com_} | {RANK_COMPETICAO.get(n, '—')} |")
    md.append("")
    md += ["## Custo por restrição (média das execuções viáveis, com peso)", "",
           "| Inst. | S1 | S2 | S3 | S4 | Total |", "|---|---|---|---|---|---|"]
    for l in linhas:
        md.append(f"| {l['instancia']} | {l['rc_media']:.1f} | {l['rs_media']:.1f} | {l['md_media']:.1f} | "
                  f"{l['cc_media']:.1f} | {l['media']:.1f} |")
    tot = {r: sum(l[f"{r}_media"] for l in linhas) for r, _ in RESTRICOES}
    soma_tot = sum(tot.values())
    md += ["", "Participação de cada restrição no custo médio somado: " +
           "; ".join(f"{nome} {100 * tot[r] / soma_tot:.0f}%" for r, nome in RESTRICOES), ""]
    with open(os.path.join(saida, "relatorio.md"), "w", encoding="utf-8") as f:
        f.write("\n".join(md))

    # ---------- 4. Tabelas LaTeX para o capítulo de Resultados ----------
    # 4a. Este trabalho contra o melhor de 10 de cada finalista. Notas: (a) os valores que diferem da Tabela 4 de
    # Müller (2008); (b) a comp15, que é a mesma instância da comp03.
    difere = {(n, k) for n in ORDEM_FINALISTAS for k in range(21) if FINALISTAS[n][k] != TABELA4_MULLER[n][k]}
    tex = [r"\begin{table}[htbp]", r"    \centering",
           r"    \caption{Resultados nas 21 instâncias (10 execuções de 65~s) e melhores resultados dos finalistas do ITC-2007}",
           r"    \label{tab:resultados_finais}", r"    \footnotesize",
           r"    \begin{tabular}{lrrrrrrrr}", r"        \toprule",
           r"        \multirow{2}{*}{\textbf{Inst.}} & \multicolumn{3}{c}{\textbf{Este trabalho}} & "
           r"\multicolumn{5}{c}{\textbf{Finalistas (melhor de 10)}} \\",
           r"        \cmidrule(lr){2-4} \cmidrule(lr){5-9}",
           r"         & \textbf{Melhor} & \textbf{Média} & \textbf{Desvio} & \textbf{Müller} & "
           r"\textbf{Lü e Hao} & \textbf{Atsuta} & \textbf{Geiger} & \textbf{Clark} \\", r"        \midrule"]
    for l, k in zip(linhas, idx):
        nome = l["instancia"] + (r"\textsuperscript{b}" if l["instancia"] == "comp15" else "")
        fins = [str(FINALISTAS[n][k]) + (r"\textsuperscript{a}" if (n, k) in difere else "") for n in ORDEM_FINALISTAS]
        tex.append(f"        {nome} & {l['melhor']} & {br(l['media'], 1)} & {br(l['desvio'] or 0, 1)} & " +
                   " & ".join(fins) + r" \\")
    tex += [r"        \midrule",
            f"        Soma & {br(soma_melhor, 0)} & & & " +
            " & ".join(br(sum(FINALISTAS[n]), 0) for n in ORDEM_FINALISTAS) + r" \\",
            r"        \bottomrule", r"    \end{tabular}",
            r"    \fonte{Elaborado pelo autor; finalistas: dados dos organizadores \cite{itc2007resultados}. "
            r"(a) A Tabela~4 de \citeonline{muller2008} traz 622 para Geiger na comp13; nos dados dos organizadores, "
            r"as dez execuções de Geiger nessa instância ficaram entre 98 e 125. (b) A comp15 é a mesma instância da "
            r"comp03: os arquivos diferem apenas no nome da instância e na forma de escrever os identificadores das "
            r"salas, e por isso os finalistas têm os mesmos melhores custos nas duas.}",
            r"\end{table}"]
    with open(os.path.join(saida, "tabela_resultados.tex"), "w", encoding="utf-8") as f:
        f.write("\n".join(tex))

    # 4b. Média das posições pelo critério da competição, sem e com as execuções deste trabalho
    if ranks_com:
        nomes_tab = {"Müller": "Müller", "Lü e Hao": "Lü e Hao", "Atsuta": r"Atsuta \textit{et al.}",
                     "Geiger": "Geiger", "Clark": r"Clark \textit{et al.}", "Este trabalho": "Este trabalho"}
        tex = [r"\begin{table}[htbp]", r"    \centering",
               r"    \caption{Média das posições por instância, pelo critério de classificação da competição}",
               r"    \label{tab:ranks}", r"    \footnotesize",
               r"    \begin{tabular}{lrr}", r"        \toprule",
               r"        \textbf{Solver} & \textbf{\shortstack{Sem este trabalho\\(50 execuções por instância)}} & "
               r"\textbf{\shortstack{Com este trabalho\\(60 execuções por instância)}} \\", r"        \midrule"]
        for n in ORDEM_FINALISTAS + ["Este trabalho"]:
            sem = br(ranks_sem[n], 2) if n in ranks_sem else "--"
            tex.append(f"        {nomes_tab[n]} & {sem} & {br(ranks_com[n], 2)} \\\\")
        tex += [r"        \bottomrule", r"    \end{tabular}",
                r"    \fonte{Elaborado pelo autor, a partir das dez execuções de cada finalista publicadas pelos "
                r"organizadores \cite{itc2007resultados} e das dez execuções da política aprendida. Em cada instância, "
                r"todas as execuções são ordenadas pelo custo, e cada solver recebe a média das posições das suas "
                r"execuções; a tabela mostra a média nas 21 instâncias. Sem este trabalho, os valores reproduzem a "
                r"classificação da competição \cite[Tabela~4]{muller2008}.}",
                r"\end{table}"]
        with open(os.path.join(saida, "tabela_ranks.tex"), "w", encoding="utf-8") as f:
            f.write("\n".join(tex))

    # ---------- 5. Gráficos ----------
    plt.rcParams.update({"font.family": "DejaVu Sans", "font.size": 9, "figure.dpi": 150,
                         "axes.titlesize": 10, "axes.titleweight": "bold", "axes.titlecolor": COR["tinta"]})
    x = np.arange(len(inst))

    # 5a. Melhor e média de 10 execuções contra o Müller e a faixa dos outros finalistas
    fig, ax = plt.subplots(figsize=(9, 4.2))
    estilo(ax)
    outros = [n for n in FINALISTAS if n != "Müller"]
    lo = [min(FINALISTAS[n][k] for n in outros) for k in idx]
    hi = [max(FINALISTAS[n][k] for n in outros) for k in idx]
    ax.vlines(x, lo, hi, color=COR["faixa"], linewidth=6, label="Outros finalistas (do melhor ao pior)", zorder=1)
    medias = [l["media"] for l in linhas]
    desv = [l["desvio"] or 0 for l in linhas]
    ax.errorbar(x + 0.18, medias, yerr=desv, fmt="none", ecolor=COR["nosso"], elinewidth=1, capsize=2, zorder=2)
    ax.scatter(x + 0.18, medias, s=22, marker="o", facecolor="white", edgecolor=COR["nosso"], linewidth=1.2,
               label="Este trabalho: média ± desvio (10 execuções)", zorder=3)
    ax.scatter(x + 0.18, [l["melhor"] for l in linhas], s=26, color=COR["nosso"], edgecolor=COR["fundo"],
               linewidth=1, label="Este trabalho: melhor de 10", zorder=4)
    ax.scatter(x - 0.18, [l["muller"] for l in linhas], s=26, marker="D", color=COR["muller"],
               edgecolor=COR["fundo"], linewidth=1, label="Müller (vencedor)", zorder=4)
    ax.set_xticks(x, [i.replace("comp", "") for i in inst])
    ax.set_xlabel("Instância (comp)", color=COR["tinta2"])
    ax.set_ylabel("Custo (restrições flexíveis)", color=COR["tinta2"])
    ax.set_title("Custo por instância: este trabalho e os finalistas do ITC-2007", loc="left", pad=34)
    ax.legend(frameon=False, fontsize=8, ncol=2, loc="lower left", bbox_to_anchor=(0, 1.0), labelcolor=COR["tinta"])
    fig.tight_layout()
    fig.savefig(os.path.join(saida, "fig_custo_por_instancia.png"))
    plt.close(fig)

    # 5a'. Distância relativa: nosso melhor (e média) dividido pelo melhor do Müller (sem o comp11, em que ele zera)
    com_ref = [(j, l) for j, l in enumerate(linhas) if l["muller"] > 0]
    fig, ax = plt.subplots(figsize=(9, 3.6))
    estilo(ax)
    xr = np.arange(len(com_ref))
    ax.bar(xr, [l["melhor"] / l["muller"] for _, l in com_ref], width=0.55, color=COR["nosso"],
           label="Melhor de 10 ÷ Müller")
    ax.scatter(xr, [l["media"] / l["muller"] for _, l in com_ref], s=18, marker="o", facecolor="white",
               edgecolor=COR["tinta2"], linewidth=1, label="Média de 10 ÷ Müller", zorder=3)
    ax.axhline(1, color=COR["muller"], linewidth=1.2, label="Müller (= 1)")
    ax.set_xticks(xr, [l["instancia"].replace("comp", "") for _, l in com_ref])
    ax.set_xlabel("Instância (comp; o comp11 fica de fora porque o Müller tem custo 0)", color=COR["tinta2"])
    ax.set_ylabel("Custo ÷ custo do Müller", color=COR["tinta2"])
    ax.set_ylim(0, None)
    ax.set_title("Distância para o vencedor, por instância", loc="left", pad=22)
    ax.legend(frameon=False, fontsize=8, ncol=3, loc="lower left", bbox_to_anchor=(0, 1.0), labelcolor=COR["tinta"])
    fig.tight_layout()
    fig.savefig(os.path.join(saida, "fig_razao_muller.png"))
    plt.close(fig)

    # 5b. Composição do custo médio por restrição, em porcentagem, por instância (barras horizontais empilhadas)
    fig, ax = plt.subplots(figsize=(7, 6.2))
    estilo(ax)
    ax.grid(axis="y", visible=False)
    ax.grid(axis="x", color=COR["grade"], linewidth=0.8)
    y = np.arange(len(inst))[::-1]
    esquerda = np.zeros(len(inst))
    for r, nome in RESTRICOES:
        vals = np.array([100 * l[f"{r}_media"] / l["media"] if l["media"] else 0 for l in linhas])
        ax.barh(y, vals, left=esquerda, height=0.62, color=COR["s" + str(RESTRICOES.index((r, nome)) + 1)],
                edgecolor=COR["fundo"], linewidth=1.5, label=nome)
        esquerda += vals
    ax.set_yticks(y, inst)
    ax.set_xlim(0, 100)
    ax.set_xlabel("Participação no custo médio (%)", color=COR["tinta2"])
    ax.set_title("Composição do custo por restrição flexível", loc="left")
    ax.legend(frameon=False, fontsize=8, ncol=4, loc="lower center", bbox_to_anchor=(0.45, -0.16),
              labelcolor=COR["tinta"])
    fig.tight_layout()
    fig.savefig(os.path.join(saida, "fig_composicao_restricoes.png"))
    plt.close(fig)

    # 5c. Soma por restrição nas comp01-14: nosso melhor de cada instância contra o resultado submetido do Müller
    k14 = [k for k in idx if k < 14]
    if len(k14) == 14:
        fig, ax = plt.subplots(figsize=(6.4, 3.6))
        estilo(ax)
        pos = np.arange(len(RESTRICOES))
        nosso = [sum(l[f"{r}_melhor"] for l in linhas if INSTANCIAS.index(l["instancia"]) < 14) for r, _ in RESTRICOES]
        dele = [sum(MULLER_SUBMETIDO[r]) for r, _ in RESTRICOES]
        ax.bar(pos - 0.17, nosso, width=0.32, color=COR["nosso"], label="Este trabalho (melhor de 10)")
        ax.bar(pos + 0.17, dele, width=0.32, color=COR["muller"], label="Müller (resultado submetido)")
        for p_, v in zip(pos - 0.17, nosso):
            ax.text(p_, v, f"{v}", ha="center", va="bottom", fontsize=8, color=COR["tinta2"])
        for p_, v in zip(pos + 0.17, dele):
            ax.text(p_, v, f"{v}", ha="center", va="bottom", fontsize=8, color=COR["tinta2"])
        ax.set_xticks(pos, [n for _, n in RESTRICOES])
        ax.set_ylabel("Custo somado nas comp01–14", color=COR["tinta2"])
        ax.set_title("Onde está a diferença para o vencedor (comp01–14)", loc="left")
        ax.legend(frameon=False, fontsize=8, labelcolor=COR["tinta"])
        fig.tight_layout()
        fig.savefig(os.path.join(saida, "fig_restricoes_vs_muller.png"))
        plt.close(fig)

    # 5d. Em que segundo cada execução encontrou o seu melhor custo
    fig, ax = plt.subplots(figsize=(9, 3.6))
    estilo(ax)
    for j, i in enumerate(inst):
        t = [float(e["tempo_melhor"]) for e in dados[i] if e["violacoes_hard"] == "0"]
        jitter = np.linspace(-0.22, 0.22, len(t)) if len(t) > 1 else [0]
        ax.scatter(j + np.array(jitter), t, s=12, color=COR["nosso"], alpha=0.75, edgecolor="none")
    ax.axhline(65, color=COR["eixo"], linewidth=0.8)
    ax.text(len(inst) - 0.5, 65.5, "limite (65 s)", ha="right", va="bottom", fontsize=8, color=COR["tinta2"])
    ax.set_xticks(np.arange(len(inst)), [i.replace("comp", "") for i in inst])
    ax.set_ylim(0, 70)
    ax.set_xlabel("Instância (comp)", color=COR["tinta2"])
    ax.set_ylabel("Segundo do melhor custo", color=COR["tinta2"])
    ax.set_title("Quando cada execução encontrou o seu melhor custo", loc="left")
    fig.tight_layout()
    fig.savefig(os.path.join(saida, "fig_tempo_do_melhor.png"))
    plt.close(fig)

    print("\n".join(md))
    print(f"\nArquivos em {saida}")


if __name__ == "__main__":
    main()
