# Gera os gráficos e as tabelas a partir dos CSVs de resultados/.
# Uso (na pasta trabalho2): .venv\Scripts\python experimentos\graficos.py

import csv
import os
import statistics

import matplotlib

matplotlib.use("Agg")  # só salva as imagens, sem abrir janela
import matplotlib.pyplot as plt
from matplotlib.patches import Patch

SAIDA = os.path.join(os.path.dirname(os.path.abspath(__file__)), "resultados")
AZUL, CORAL, VERDE, AMBAR, ROXO = "#0f4c5c", "#c94a30", "#2f7d4a", "#d99a00", "#7a3b69"


def ler(nome):
    with open(os.path.join(SAIDA, nome), encoding="utf-8-sig", newline="") as arquivo:
        return list(csv.DictReader(arquivo, delimiter=";"))


def media(linhas, campo):
    return statistics.mean(float(l[campo]) for l in linhas)


def seg(ms):
    return f"{ms / 1000:.2f}".replace(".", ",")


def salvar(figura, nome):
    # vírgula decimal no eixo vertical
    figura.axes[0].yaxis.set_major_formatter(lambda v, _: f"{v:g}".replace(".", ","))
    figura.tight_layout()
    figura.savefig(os.path.join(SAIDA, nome), dpi=150)
    plt.close(figura)


def grafico1(linhas):
    nomes = [f"Fornecedor {l}" for l in "ABCD"] + ["Total"]
    valores = [media(linhas, f"tempo_{l}_ms") / 1000 for l in "ABCD"]
    valores.append(media(linhas, "tempo_total_ms") / 1000)
    figura, eixo = plt.subplots(figsize=(8, 4.5))
    barras = eixo.bar(nomes, valores, color=[AZUL] * 4 + [CORAL])
    eixo.bar_label(barras, labels=[f"{v:.2f} s".replace(".", ",") for v in valores], padding=3)
    eixo.set_ylabel("Tempo médio (s)")
    eixo.set_title("Experimento 1: funcionamento normal")
    eixo.set_ylim(0, max(valores) * 1.2)
    salvar(figura, "grafico_1_normal.png")


def grafico2(linhas):
    figura, eixo = plt.subplots(figsize=(8, 4.5))
    for cenario, cor, rotulo in (("um fornecedor (D)", AZUL, "atraso só no D"),
                                 ("os quatro fornecedores", CORAL, "atraso nos quatro")):
        grupo = [l for l in linhas if l["cenario"] == cenario]
        atrasos = sorted({float(l["atraso_s"]) for l in grupo})
        tempos = [media([l for l in grupo if float(l["atraso_s"]) == a], "tempo_total_ms") / 1000
                  for a in atrasos]
        # não liga os pontos dos dois lados do timeout: não há medida no meio
        for i, dentro in enumerate((True, False)):
            pontos = [(a, v) for a, v in zip(atrasos, tempos) if (a < 3) == dentro]
            eixo.plot(*zip(*pontos), marker="o", color=cor, label=rotulo if i == 0 else None,
                      linewidth=2 if cor == AZUL else 1.5,
                      markersize=9 if cor == AZUL else 5)
    eixo.axvline(3, color="gray", linestyle="--", label="timeout (3 s)")
    eixo.set_xlabel("Atraso configurado (s)")
    eixo.set_ylabel("Tempo total médio (s)")
    eixo.set_title("Experimento 2: latência")
    eixo.set_ylim(bottom=0)
    eixo.legend()
    salvar(figura, "grafico_2_latencia.png")


def cor_passo(l):
    if l["teste_disjuntor"] == "sim":
        return ROXO
    return {"sucesso": VERDE, "circuito_aberto": AMBAR}.get(l["status_C"], CORAL)


def grafico3(linhas):
    figura, eixo = plt.subplots(figsize=(9, 4.8))
    passos = [int(l["passo"]) for l in linhas]
    tempos = [float(l["tempo_total_ms"]) / 1000 for l in linhas]
    barras = eixo.bar(passos, tempos, color=[cor_passo(l) for l in linhas])
    eixo.bar_label(barras, labels=[f"{t:.1f}".replace(".", ",") for t in tempos], padding=2, fontsize=8)
    eixo.set_xticks(passos)
    eixo.set_xlabel("Pesquisa (na ordem em que foi feita)")
    eixo.set_ylabel("Tempo total (s)")
    eixo.set_title("Experimento 4: disjuntor do fornecedor C")
    eixo.set_ylim(0, max(tempos) * 1.35)
    eixo.legend(handles=[Patch(color=VERDE, label="C respondeu"), Patch(color=CORAL, label="C falhou"),
                         Patch(color=AMBAR, label="C bloqueado"),
                         Patch(color=ROXO, label="teste do disjuntor")], ncol=4, fontsize=8)
    salvar(figura, "grafico_3_disjuntor.png")


def grafico4(linhas):
    clientes = sorted({int(l["clientes"]) for l in linhas})
    grupos = [[l for l in linhas if int(l["clientes"]) == c] for c in clientes]
    figura, eixo = plt.subplots(figsize=(8, 4.5))
    eixo.plot(clientes, [media(g, "medio_ms") / 1000 for g in grupos], marker="o", color=AZUL, label="média")
    maximos = [max(float(l["maximo_ms"]) for l in g) / 1000 for g in grupos]
    eixo.plot(clientes, maximos, marker="o", color=CORAL, label="máximo")
    eixo.set_xticks(clientes)
    eixo.set_xlabel("Pesquisas simultâneas")
    eixo.set_ylabel("Tempo visto pelo cliente (s)")
    eixo.set_title("Experimento 5: múltiplas requisições")
    eixo.set_ylim(0, max(maximos) * 1.3)
    eixo.legend()
    salvar(figura, "grafico_4_simultaneas.png")


def tabela(titulo, cabecalho, linhas):
    texto = [f"## {titulo}", "", "| " + " | ".join(cabecalho) + " |",
             "|" + "---|" * len(cabecalho)]
    texto += ["| " + " | ".join(str(v) for v in linha) + " |" for linha in linhas]
    return texto + [""]


def tabelas(e1, e2, e3, e4, e5, e6):
    texto = ["# Resultados dos experimentos", "",
             "Tempos em segundos. Gerado por `graficos.py` a partir dos CSVs desta pasta.", ""]

    texto += tabela(f"Experimento 1: funcionamento normal ({len(e1)} repetições)",
                    ["Medida", "Média", "Mínimo", "Máximo"],
                    [[nome, seg(media(e1, campo)), seg(min(float(l[campo]) for l in e1)),
                      seg(max(float(l[campo]) for l in e1))]
                     for nome, campo in [(f"Fornecedor {l}", f"tempo_{l}_ms") for l in "ABCD"]
                     + [("Total no backend", "tempo_total_ms"), ("Visto pelo cliente", "tempo_cliente_ms")]])
    texto += [f"Resultados recebidos em cada pesquisa: {', '.join(sorted({l['resultados'] for l in e1}))}.", ""]

    linhas = []
    for chave in dict.fromkeys((l["cenario"], l["atraso_s"]) for l in e2):
        g = [l for l in e2 if (l["cenario"], l["atraso_s"]) == chave]
        linhas.append([chave[0], chave[1].replace(".", ","), seg(media(g, "tempo_total_ms")),
                       g[0]["status_D"], g[0]["tentativas_D"], g[0]["resultados"]])
    texto += tabela("Experimento 2: latência (média de cada condição)",
                    ["Atraso em", "Atraso (s)", "Total", "Status do D", "Tentativas do D", "Resultados"], linhas)

    texto += tabela("Experimento 3: fornecedor C derrubado durante a consulta",
                    ["Repetição", "Total", "Status do C", "Tentativas", "Resultados", "Parcial"],
                    [[l["repeticao"], seg(float(l["tempo_total_ms"])), l["status_C"], l["tentativas_C"],
                      l["resultados"], l["parcial"]] for l in e3])

    texto += tabela("Experimento 4: falhas recorrentes e disjuntor",
                    ["Pesquisa", "Situação", "Total", "Status do C", "Tentativas", "Circuito depois", "Teste", "Resultados"],
                    [[l["passo"], l["situacao"], seg(float(l["tempo_total_ms"])), l["status_C"], l["tentativas_C"],
                      l["circuito_C"], l["teste_disjuntor"], l["resultados"]] for l in e4])

    linhas = []
    for c in sorted({int(l["clientes"]) for l in e5}):
        g = [l for l in e5 if int(l["clientes"]) == c]
        linhas.append([c, seg(min(float(l["minimo_ms"]) for l in g)), seg(media(g, "medio_ms")),
                       seg(max(float(l["maximo_ms"]) for l in g)),
                       f"{sum(int(l['completas']) for l in g)} de {c * len(g)}"])
    texto += tabela("Experimento 5: múltiplas requisições simultâneas",
                    ["Simultâneas", "Mínimo", "Média", "Máximo", "Respostas completas"], linhas)

    texto += tabela("Experimento 6: recuperação sem reiniciar o backend",
                    ["Repetição", "B desligado", "Resultados", "B religado", "Resultados", "Total depois"],
                    [[l["repeticao"], l["status_B_desligado"], l["resultados_desligado"], l["status_B_religado"],
                      l["resultados_religado"], seg(float(l["tempo_religado_ms"]))] for l in e6])

    with open(os.path.join(SAIDA, "resultados.md"), "w", encoding="utf-8") as arquivo:
        arquivo.write("\n".join(texto))


def main():
    dados = [ler(n) for n in ("exp1_normal.csv", "exp2_latencia.csv", "exp3_indisponivel.csv",
                              "exp4_disjuntor.csv", "exp5_simultaneas.csv", "exp6_recuperacao.csv")]
    grafico1(dados[0])
    grafico2(dados[1])
    grafico3(dados[3])
    grafico4(dados[4])
    tabelas(*dados)
    print(f"Gráficos e tabelas gravados em {SAIDA}")


if __name__ == "__main__":
    main()
