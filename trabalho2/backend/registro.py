# Registro das consultas e falhas em CSV (uma linha por fornecedor em cada pesquisa).

import csv
import os
import threading
from datetime import datetime

CABECALHO = [
    "data_hora", "pesquisa", "destino", "servico", "status", "tempo_ms",
    "tentativas", "novas_tentativas", "houve_timeout", "erro", "circuito",
    "disponivel", "tempo_total_ms", "teste_disjuntor",
]


class Registro:
    def __init__(self, caminho):
        self.caminho = caminho
        self._trava = threading.Lock()

    def gravar(self, pesquisa, destino, resultados, total_ms):
        agora = datetime.now().strftime("%Y-%m-%d %H:%M:%S")
        # evita que o texto digitado vire uma fórmula ao abrir no Excel
        if destino.startswith(("=", "+", "-", "@", "\t", "\r")):
            destino = "'" + destino

        linhas = []
        for r in resultados:
            # erros de todas as tentativas (sem repetir), mesmo que a última dê certo
            erro = " | ".join(dict.fromkeys(r["erros"])) or r["mensagem"]
            linhas.append([
                agora, pesquisa, destino, r["fonte"], r["status"], r["tempo_ms"],
                r["tentativas"], max(0, r["tentativas"] - 1),
                "sim" if "timeout" in r["falhas"] else "nao",
                erro, r["circuito"],
                "sim" if r["status"] == "sucesso" else "nao", total_ms,
                "sim" if r["teste_disjuntor"] else "nao",
            ])

        with self._trava:
            novo = not os.path.exists(self.caminho) or os.path.getsize(self.caminho) == 0
            with open(self.caminho, "a", newline="", encoding="utf-8-sig" if novo else "utf-8") as arquivo:
                escritor = csv.writer(arquivo, delimiter=";")
                if novo:
                    escritor.writerow(CABECALHO)
                escritor.writerows(linhas)
