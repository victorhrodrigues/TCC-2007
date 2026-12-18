"""
Compara a política aprendida (D) com a aleatória (D-B) na rodada final: 21 instâncias, seeds 1-10, 65 s.

- teste de Wilcoxon pareado por (instância, seed): geral (aproximação normal) e por instância (exato, n = 10);
- o que cada política escolheu: ações da Fase 2 e doses de perturbação (lidas da linha RESUMO dos logs);
- em que segundo cada execução achou o seu melhor custo.

Uso (Python com numpy e matplotlib, ex.: C:\\Python314):
    py comparar_politicas.py
    py comparar_politicas.py --aprendida resultados/final_D --aleatoria resultados/final_DB
"""
import argparse
import csv
import glob
import itertools
import json
import math
import os
import statistics

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np

INSTANCIAS = [f"comp{i:02d}" for i in range(1, 22)]
DOSES = [0.1, 0.2, 0.3, 0.4, 0.5]
ACOES = {"1": "A1 gargalo", "3": "A3 troca tabu", "4": "A4 sala", "6": "A6 período"}
COR = {"D": "#2a78d6", "DB": "#eb6834", "tinta": "#0b0b0b", "tinta2": "#52514e", "eixo": "#898781",
       "grade": "#e1e0d9", "fundo": "#fcfcfb"}


def ler(pasta, config):
    """ (instância, seed) -> linha do CSV + o RESUMO do log """
    dados = {}
    for arquivo in glob.glob(os.path.join(pasta, "*", "execucoes.csv")):
        with open(arquivo, newline="", encoding="utf-8") as f:
            for l in csv.DictReader(f):
                if l["configuracao"] != config or float(l["tempo_limite"]) != 65:
                    continue
                log = glob.glob(os.path.join(pasta, "*", f"config_{config}", "*", f"{l['instancia']}_seed{l['seed']}.log"))
                resumo = None
                if log:
                    with open(log[0], encoding="utf-8") as g:
                        resumo = next((json.loads(x[len("RESUMO "):]) for x in g if x.startswith("RESUMO ")), None)
                dados[(l["instancia"], int(l["seed"]))] = {**l, "resumo": resumo}
    return dados


def postos(valores):
    """ Postos de 1 a n, com empates recebendo a média """
    ordem = sorted(range(len(valores)), key=lambda i: valores[i])
    r = [0.0] * len(valores)
    i = 0
    while i < len(ordem):
        j = i
        while j + 1 < len(ordem) and valores[ordem[j + 1]] == valores[ordem[i]]:
            j += 1
        for k in range(i, j + 1):
            r[ordem[k]] = (i + j) / 2 + 1
        i = j + 1
    return r


def wilcoxon_normal(dif):
    """ Wilcoxon pareado bilateral, aproximação normal com correção de empates (zeros descartados) """
    d = [x for x in dif if x != 0]
    n = len(d)
    if n == 0:
        return 0, 1.0, 0
    r = postos([abs(x) for x in d])
    w_mais = sum(rk for rk, x in zip(r, d) if x > 0)
    media = n * (n + 1) / 4
    empates = {}
    for x in (abs(v) for v in d):
        empates[x] = empates.get(x, 0) + 1
    var = n * (n + 1) * (2 * n + 1) / 24 - sum(t ** 3 - t for t in empates.values()) / 48
    z = (w_mais - media) / math.sqrt(var) if var > 0 else 0
    p = math.erfc(abs(z) / math.sqrt(2))
    return w_mais, p, n


def wilcoxon_exato(dif):
    """ Wilcoxon pareado bilateral exato (enumera os 2^n sinais; n <= 20) """
    d = [x for x in dif if x != 0]
    n = len(d)
    if n == 0:
        return 1.0
    r = postos([abs(x) for x in d])
    w_obs = sum(rk for rk, x in zip(r, d) if x > 0)
    centro = sum(r) / 2
    extremos = sum(1 for sinais in itertools.product((0, 1), repeat=n)
                   if abs(sum(rk for rk, s in zip(r, sinais) if s) - centro) >= abs(w_obs - centro) - 1e-9)
    return extremos / 2 ** n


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
    p.add_argument("--aprendida", default=os.path.join("resultados", "final_D"))
    p.add_argument("--aleatoria", default=os.path.join("resultados", "final_DB"))
    args = p.parse_args()
    saida = os.path.join(args.aprendida, "analise")
    os.makedirs(saida, exist_ok=True)

    d = ler(args.aprendida, "D")
    b = ler(args.aleatoria, "D-B")
    pares = sorted(set(d) & set(b))
    inst = [i for i in INSTANCIAS if any(k[0] == i for k in pares)]
    print(f"pares (instância, seed): {len(pares)}")

    # ---------- 1. Teste geral e por instância ----------
    dif_rel = [(int(d[k]["custo"]) - int(b[k]["custo"])) / max(int(b[k]["custo"]), 1) for k in pares]
    dif_abs = [int(d[k]["custo"]) - int(b[k]["custo"]) for k in pares]
    w, p_geral, n_ef = wilcoxon_normal(dif_rel)
    melhor_d = sum(x < 0 for x in dif_abs)
    melhor_b = sum(x > 0 for x in dif_abs)
    linhas = []
    for i in inst:
        ks = [k for k in pares if k[0] == i]
        cd = [int(d[k]["custo"]) for k in ks]
        cb = [int(b[k]["custo"]) for k in ks]
        dif = [x - y for x, y in zip(cd, cb)]
        td = [float(d[k]["tempo_melhor"]) for k in ks]
        tb = [float(b[k]["tempo_melhor"]) for k in ks]
        linhas.append({
            "instancia": i, "pares": len(ks),
            "media_D": statistics.mean(cd), "media_DB": statistics.mean(cb),
            "melhor_D": min(cd), "melhor_DB": min(cb),
            "dif_media_pct": 100 * (statistics.mean(cd) - statistics.mean(cb)) / statistics.mean(cb),
            "D_melhor_em": sum(x < 0 for x in dif), "DB_melhor_em": sum(x > 0 for x in dif),
            "p_exato": wilcoxon_exato(dif),
            "tempo_melhor_mediana_D": statistics.median(td), "tempo_melhor_mediana_DB": statistics.median(tb),
        })
    with open(os.path.join(saida, "D_vs_DB_por_instancia.csv"), "w", newline="", encoding="utf-8") as f:
        w_ = csv.DictWriter(f, list(linhas[0]))
        w_.writeheader()
        w_.writerows(linhas)

    # ---------- 2. Escolhas: ações da Fase 2 e doses ----------
    def soma_escolhas(dados, campo):
        tot = {}
        for k in pares:
            r = dados[k]["resumo"] or {}
            for a, c in (r.get(campo) or {}).items():
                tot[a] = tot.get(a, 0) + c
        return tot
    acoes_d, acoes_b = soma_escolhas(d, "escolhas_fase2"), soma_escolhas(b, "escolhas_fase2")
    doses_d, doses_b = soma_escolhas(d, "escolhas_dose"), soma_escolhas(b, "escolhas_dose")
    mov_d, mel_d = soma_escolhas(d, "movimentos_fase2"), soma_escolhas(d, "melhoras_fase2")
    mov_b, mel_b = soma_escolhas(b, "movimentos_fase2"), soma_escolhas(b, "melhoras_fase2")

    def fracao(tot, chaves):
        s = sum(tot.get(c, 0) for c in chaves)
        return [tot.get(c, 0) / s if s else 0 for c in chaves]

    # ---------- 3. Relatório ----------
    md = ["# Política aprendida (D) × aleatória (D-B) — rodada final, 65 s", "",
          f"- pares (instância, seed): {len(pares)}",
          f"- D melhor em {melhor_d}, D-B melhor em {melhor_b}, empates {len(pares) - melhor_d - melhor_b}",
          f"- diferença relativa mediana (D − D-B) / D-B: {100 * statistics.median(dif_rel):+.1f}%; "
          f"média: {100 * statistics.mean(dif_rel):+.1f}%",
          f"- soma das médias por instância: D {sum(l['media_D'] for l in linhas):.0f}, "
          f"D-B {sum(l['media_DB'] for l in linhas):.0f}",
          f"- soma dos melhores de 10: D {sum(l['melhor_D'] for l in linhas)}, D-B {sum(l['melhor_DB'] for l in linhas)}",
          f"- Wilcoxon pareado (diferença relativa, {n_ef} pares sem empate): W+ = {w:.0f}, p = {p_geral:.4f}", "",
          "## Por instância (Wilcoxon exato, 10 pares)", "",
          "| Inst. | Média D | Média D-B | Dif. | D melhor em | D-B melhor em | p | Melhor D | Melhor D-B |",
          "|---|---|---|---|---|---|---|---|---|"]
    for l in linhas:
        md.append(f"| {l['instancia']} | {l['media_D']:.1f} | {l['media_DB']:.1f} | {l['dif_media_pct']:+.1f}% | "
                  f"{l['D_melhor_em']} | {l['DB_melhor_em']} | {l['p_exato']:.3f} | {l['melhor_D']} | {l['melhor_DB']} |")
    sig_d = [l["instancia"] for l in linhas if l["p_exato"] < 0.05 and l["dif_media_pct"] < 0]
    sig_b = [l["instancia"] for l in linhas if l["p_exato"] < 0.05 and l["dif_media_pct"] > 0]
    md += ["", f"Diferença significativa (p < 0,05) a favor da D: {sig_d or 'nenhuma'}; a favor da D-B: {sig_b or 'nenhuma'}. "
           "Com 21 testes, cerca de 1 resultado com p < 0,05 é esperado só por acaso.", "",
           "## O que cada política escolheu", "",
           "| Ação (Fase 2) | D | D-B | Taxa de melhora D | Taxa de melhora D-B |", "|---|---|---|---|---|"]
    fd, fb = fracao(acoes_d, list(ACOES)), fracao(acoes_b, list(ACOES))
    for (a, nome), x, y in zip(ACOES.items(), fd, fb):
        td = mel_d.get(a, 0) / mov_d[a] if mov_d.get(a) else 0
        tb = mel_b.get(a, 0) / mov_b[a] if mov_b.get(a) else 0
        md.append(f"| {nome} | {100 * x:.0f}% | {100 * y:.0f}% | {100 * td:.2f}% | {100 * tb:.2f}% |")
    md += ["", "| Dose | D | D-B |", "|---|---|---|"]
    gd, gb = fracao(doses_d, [str(i) for i in range(5)]), fracao(doses_b, [str(i) for i in range(5)])
    for ds, x, y in zip(DOSES, gd, gb):
        md.append(f"| {ds:.0%} | {100 * x:.0f}% | {100 * y:.0f}% |")
    pert_d = mov_d.get("0", 0) / sum(mov_d.values()) if mov_d else 0
    pert_b = mov_b.get("0", 0) / sum(mov_b.values()) if mov_b else 0
    md += ["", f"Movimentos de perturbação na Fase 2: D {100 * pert_d:.1f}%, D-B {100 * pert_b:.1f}%.", ""]
    with open(os.path.join(saida, "relatorio_D_vs_DB.md"), "w", encoding="utf-8") as f:
        f.write("\n".join(md))

    # ---------- 4. Gráficos ----------
    plt.rcParams.update({"font.family": "DejaVu Sans", "font.size": 9, "figure.dpi": 150,
                         "axes.titlesize": 10, "axes.titleweight": "bold", "axes.titlecolor": COR["tinta"]})
    x = np.arange(len(inst))

    # 4a. Diferença da média por instância (D − D-B), em % da D-B; abaixo de zero, a aprendida é melhor
    fig, ax = plt.subplots(figsize=(9, 3.6))
    estilo(ax)
    vals = [l["dif_media_pct"] for l in linhas]
    ax.bar(x, vals, width=0.55, color=COR["D"])
    ax.axhline(0, color=COR["eixo"], linewidth=0.8)
    for xi, l in zip(x, linhas):
        if l["p_exato"] < 0.05:
            v = l["dif_media_pct"]
            ax.text(xi, v + (1 if v >= 0 else -1), "*", ha="center", va="bottom" if v >= 0 else "top",
                    fontsize=11, color=COR["tinta"])
    ax.set_xticks(x, [i.replace("comp", "") for i in inst])
    ax.set_xlabel("Instância (comp); * = diferença significativa (Wilcoxon exato, valor-p < 0,05)", color=COR["tinta2"])
    ax.set_ylabel("Média aprendida − média aleatória\n(% da aleatória)", color=COR["tinta2"])
    ax.set_title("Política aprendida contra a aleatória: abaixo de zero, a aprendida é melhor", loc="left")
    fig.tight_layout()
    fig.savefig(os.path.join(saida, "fig_D_vs_DB.png"))
    plt.close(fig)

    # 4b. Escolhas: ações da Fase 2 e doses, D contra D-B
    fig, (a1, a2) = plt.subplots(1, 2, figsize=(9, 3.4), gridspec_kw={"width_ratios": [4, 5]})
    for ax, rotulos, xd, xb, titulo in ((a1, list(ACOES.values()), fd, fb, "Ações da Fase 2"),
                                        (a2, [f"{v:.0%}" for v in DOSES], gd, gb, "Doses de perturbação")):
        estilo(ax)
        pos = np.arange(len(rotulos))
        ax.bar(pos - 0.18, [100 * v for v in xd], width=0.34, color=COR["D"], label="Aprendida")
        ax.bar(pos + 0.18, [100 * v for v in xb], width=0.34, color=COR["DB"], label="Aleatória")
        ax.set_xticks(pos, rotulos, fontsize=8)
        ax.set_ylabel("% das escolhas", color=COR["tinta2"])
        ax.set_title(titulo, loc="left")
    a1.legend(frameon=False, fontsize=8, loc="upper left", labelcolor=COR["tinta"])
    fig.tight_layout()
    fig.savefig(os.path.join(saida, "fig_escolhas_D_vs_DB.png"))
    plt.close(fig)

    # 4c. Em que segundo apareceu o melhor custo (mediana por instância)
    fig, ax = plt.subplots(figsize=(9, 3.4))
    estilo(ax)
    ax.scatter(x - 0.12, [l["tempo_melhor_mediana_D"] for l in linhas], s=26, color=COR["D"],
               edgecolor=COR["fundo"], linewidth=1, label="Aprendida", zorder=3)
    ax.scatter(x + 0.12, [l["tempo_melhor_mediana_DB"] for l in linhas], s=26, marker="D", color=COR["DB"],
               edgecolor=COR["fundo"], linewidth=1, label="Aleatória", zorder=3)
    ax.axhline(65, color=COR["eixo"], linewidth=0.8)
    ax.set_ylim(0, 70)
    ax.set_xticks(x, [i.replace("comp", "") for i in inst])
    ax.set_xlabel("Instância (comp)", color=COR["tinta2"])
    ax.set_ylabel("Segundo do melhor custo (mediana)", color=COR["tinta2"])
    ax.set_title("Quando o melhor custo foi encontrado", loc="left", pad=20)
    ax.legend(frameon=False, fontsize=8, ncol=2, loc="lower left", bbox_to_anchor=(0, 1.0), labelcolor=COR["tinta"])
    fig.tight_layout()
    fig.savefig(os.path.join(saida, "fig_tempo_D_vs_DB.png"))
    plt.close(fig)

    print("\n".join(md))
    print(f"\nArquivos em {saida}")


if __name__ == "__main__":
    main()
