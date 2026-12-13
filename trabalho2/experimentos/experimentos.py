# Os 6 experimentos do Trabalho 2. Sobe os fornecedores e o backend em processos
# separados, faz as medições e grava um CSV por experimento.
# Uso (na pasta trabalho2): .venv\Scripts\python experimentos\experimentos.py
#      --rapido   poucas repetições, grava em resultados_rapido/ (só para testar)
# Feche o sistema antes: o script usa as portas 6001 a 6004 e 8080.

import csv
import os
import socket
import subprocess
import sys
import threading
import time
from concurrent.futures import ThreadPoolExecutor

import requests

PASTA = os.path.dirname(os.path.abspath(__file__))
RAIZ = os.path.dirname(PASTA)
RAPIDO = "--rapido" in sys.argv
SAIDA = os.path.join(PASTA, "resultados_rapido" if RAPIDO else "resultados")

BACKEND = "http://127.0.0.1:8080"
PORTAS = {"A": 6001, "B": 6002, "C": 6003, "D": 6004}
ATRASOS = {"A": 0.5, "B": 1.0, "C": 1.5, "D": 2.0}
PESQUISA = {"destino": "Rio de Janeiro", "checkin": "20/12/2026",
            "checkout": "25/12/2026", "hospedes": "2"}
TEMPO_ABERTO = 15  # o mesmo do backend

processos = {}


def repeticoes(n):
    return 1 if RAPIDO else n


def porta_aberta(porta):
    with socket.socket() as s:
        s.settimeout(0.2)
        return s.connect_ex(("127.0.0.1", porta)) == 0


def iniciar(nome, argumentos, porta):
    ambiente = dict(os.environ, REGISTRO_FALHAS=os.path.join(SAIDA, "registro_experimentos.csv"))
    processos[nome] = subprocess.Popen([sys.executable] + argumentos, env=ambiente,
                                       stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
    limite = time.time() + 15
    while not porta_aberta(porta):
        if time.time() > limite:
            raise RuntimeError(f"{nome} não subiu na porta {porta}")
        time.sleep(0.1)


def parar(nome):
    processo = processos.pop(nome, None)
    if processo:
        processo.kill()
        processo.wait()


def ligar_fornecedor(letra):
    iniciar(letra, [os.path.join(RAIZ, "fornecedores", "fornecedor.py"),
                    letra, str(PORTAS[letra]), str(ATRASOS[letra])], PORTAS[letra])


def reiniciar_backend():
    """Backend novo = disjuntores fechados e sem histórico."""
    parar("backend")
    iniciar("backend", [os.path.join(RAIZ, "backend", "app.py")], 8080)


def condicao(letra, **campos):
    url = f"http://127.0.0.1:{PORTAS[letra]}/admin/estado"
    requests.post(url, json=campos, timeout=5).raise_for_status()


def normalizar_fornecedores():
    for letra, porta in PORTAS.items():
        requests.post(f"http://127.0.0.1:{porta}/admin/normal", timeout=5).raise_for_status()


def pesquisar():
    inicio = time.perf_counter()
    resposta = requests.get(BACKEND + "/api/pesquisa", params=PESQUISA, timeout=60)
    resposta.raise_for_status()
    dados = resposta.json()
    dados["tempo_cliente_ms"] = round((time.perf_counter() - inicio) * 1000)
    return dados


def fornecedor(dados, letra):
    return next(f for f in dados["fornecedores"] if f["fonte"].endswith(letra))


def gravar(nome, linhas):
    with open(os.path.join(SAIDA, nome), "w", newline="", encoding="utf-8-sig") as arquivo:
        escritor = csv.DictWriter(arquivo, fieldnames=list(linhas[0]), delimiter=";")
        escritor.writeheader()
        escritor.writerows(linhas)


def experimento1():
    reiniciar_backend()
    pesquisar()  # aquecimento, descartado
    linhas = []
    for i in range(repeticoes(10)):
        d = pesquisar()
        linha = {"repeticao": i + 1, "tempo_total_ms": d["tempo_total_ms"],
                 "tempo_cliente_ms": d["tempo_cliente_ms"], "resultados": len(d["hospedagens"])}
        for letra in PORTAS:
            linha[f"tempo_{letra}_ms"] = fornecedor(d, letra)["tempo_ms"]
        linhas.append(linha)
    gravar("exp1_normal.csv", linhas)


def experimento2():
    linhas = []
    cenarios = [("um fornecedor (D)", "D", [0.5, 1, 2, 2.5, 4, 8]),
                ("os quatro fornecedores", "ABCD", [0.5, 1, 2, 2.5, 4])]
    for nome, letras, valores in cenarios:
        for atraso in valores:
            for i in range(repeticoes(3)):
                reiniciar_backend()
                normalizar_fornecedores()
                for letra in letras:
                    condicao(letra, atraso=atraso)
                d = pesquisar()
                alvo = fornecedor(d, "D")
                linhas.append({"cenario": nome, "atraso_s": atraso, "repeticao": i + 1,
                               "tempo_total_ms": d["tempo_total_ms"], "status_D": alvo["status"],
                               "tentativas_D": alvo["tentativas"], "resultados": len(d["hospedagens"])})
    normalizar_fornecedores()
    gravar("exp2_latencia.csv", linhas)


def experimento3():
    linhas = []
    for i in range(repeticoes(5)):
        reiniciar_backend()
        resposta = {}
        consulta = threading.Thread(target=lambda: resposta.update(pesquisar()))
        consulta.start()
        time.sleep(0.5)
        parar("C")  # derruba o C enquanto ele ainda estava "processando" o pedido
        consulta.join()
        c = fornecedor(resposta, "C")
        linhas.append({"repeticao": i + 1, "tempo_total_ms": resposta["tempo_total_ms"],
                       "status_C": c["status"], "tentativas_C": c["tentativas"],
                       "resultados": len(resposta["hospedagens"]),
                       "parcial": "sim" if resposta["parcial"] else "nao"})
        ligar_fornecedor("C")
    gravar("exp3_indisponivel.csv", linhas)


def experimento4():
    reiniciar_backend()
    linhas = []

    def passo(situacao):
        d = pesquisar()
        c = fornecedor(d, "C")
        linhas.append({"passo": len(linhas) + 1, "situacao": situacao,
                       "tempo_total_ms": d["tempo_total_ms"], "status_C": c["status"],
                       "tentativas_C": c["tentativas"], "circuito_C": c["circuito"],
                       "teste_disjuntor": "sim" if c["teste_disjuntor"] else "nao",
                       "resultados": len(d["hospedagens"])})

    passo("C ligado")
    passo("C ligado")
    parar("C")
    for _ in range(5):
        passo("C desligado")
    time.sleep(TEMPO_ABERTO + 0.5)
    passo("C desligado, após 15 s")
    passo("C desligado")
    ligar_fornecedor("C")
    passo("C religado")
    time.sleep(TEMPO_ABERTO + 0.5)
    passo("C religado, após 15 s")
    passo("C religado")
    gravar("exp4_disjuntor.csv", linhas)


def experimento5():
    linhas = []
    for clientes in [1, 5, 10, 20, 50]:
        for i in range(repeticoes(3)):
            reiniciar_backend()
            with ThreadPoolExecutor(max_workers=clientes) as executor:
                respostas = list(executor.map(lambda _: pesquisar(), range(clientes)))
            tempos = [r["tempo_cliente_ms"] for r in respostas]
            linhas.append({"clientes": clientes, "repeticao": i + 1, "minimo_ms": min(tempos),
                           "medio_ms": round(sum(tempos) / len(tempos)), "maximo_ms": max(tempos),
                           "completas": sum(len(r["hospedagens"]) == 8 for r in respostas)})
    gravar("exp5_simultaneas.csv", linhas)


def experimento6():
    linhas = []
    for i in range(repeticoes(5)):
        reiniciar_backend()
        parar("B")
        fora = pesquisar()
        ligar_fornecedor("B")
        depois = pesquisar()
        linhas.append({"repeticao": i + 1,
                       "status_B_desligado": fornecedor(fora, "B")["status"],
                       "resultados_desligado": len(fora["hospedagens"]),
                       "status_B_religado": fornecedor(depois, "B")["status"],
                       "resultados_religado": len(depois["hospedagens"]),
                       "tempo_religado_ms": depois["tempo_total_ms"],
                       "backend_reiniciado": "nao"})
    gravar("exp6_recuperacao.csv", linhas)


def main():
    ocupadas = [p for p in [*PORTAS.values(), 8080] if porta_aberta(p)]
    if ocupadas:
        print(f"Portas em uso: {ocupadas}. Feche o sistema antes de rodar os experimentos.")
        sys.exit(1)

    os.makedirs(SAIDA, exist_ok=True)
    registro = os.path.join(SAIDA, "registro_experimentos.csv")
    if os.path.exists(registro):
        os.remove(registro)  # o registro é desta execução

    try:
        for letra in PORTAS:
            ligar_fornecedor(letra)
        for numero, funcao in enumerate([experimento1, experimento2, experimento3,
                                         experimento4, experimento5, experimento6], 1):
            inicio = time.time()
            funcao()
            print(f"Experimento {numero} concluído em {time.time() - inicio:.0f} s", flush=True)
    finally:
        for nome in list(processos):
            parar(nome)


if __name__ == "__main__":
    main()
