# Teste automático: sobe 4 fornecedores e o backend em portas livres e confere o
# comportamento normal e as falhas (indisponível, timeout, retry e disjuntor).
# Uso (na pasta trabalho2): .venv\Scripts\python testes\teste_sistema.py

import csv
import logging
import os
import sys
import tempfile
import threading
import time

import requests
from werkzeug.serving import make_server

PASTA = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.join(PASTA, "fornecedores"))
sys.path.insert(0, os.path.join(PASTA, "backend"))

from app import criar_app as criar_backend  # noqa: E402
from disjuntor import Disjuntor  # noqa: E402
from fornecedor import criar_app as criar_fornecedor  # noqa: E402

logging.getLogger("werkzeug").setLevel(logging.ERROR)

PESQUISA = {"destino": "Rio de Janeiro", "checkin": "10/12/2026",
            "checkout": "15/12/2026", "hospedes": "2"}
total = 0
falhas = 0


def confere(descricao, condicao):
    global total, falhas
    total += 1
    if not condicao:
        falhas += 1
    print(f"[{'OK' if condicao else 'FALHOU'}] {descricao}")


def subir(app):
    servidor = make_server("127.0.0.1", 0, app, threaded=True)  # porta 0 = qualquer livre
    threading.Thread(target=servidor.serve_forever, daemon=True).start()
    return servidor, f"http://127.0.0.1:{servidor.server_port}"


def mudar(endereco, **campos):
    requests.post(endereco + "/admin/estado", json=campos, timeout=5).raise_for_status()


def pesquisar(backend, **troca):
    resposta = requests.get(backend + "/api/pesquisa", params={**PESQUISA, **troca}, timeout=60)
    return resposta.status_code, resposta.json()


def por_fonte(dados):
    return {f["fonte"][-1]: f for f in dados["fornecedores"]}


def main():
    fornecedores = {letra: subir(criar_fornecedor(letra, 0.1)) for letra in "ABCD"}
    lista = [(f"Fornecedor {letra}", endereco) for letra, (_, endereco) in fornecedores.items()]
    arquivo = os.path.join(tempfile.mkdtemp(), "registro.csv")
    _, backend = subir(criar_backend(lista, timeout=1, max_tentativas=2, intervalo=0.2,
                                     limite_falhas=3, tempo_aberto=2, arquivo_registro=arquivo))
    a, b, c, d = (fornecedores[letra][1] for letra in "ABCD")

    print("\n--- funcionamento normal ---")
    codigo, dados = pesquisar(backend)
    precos = [h["preco_total"] for h in dados["hospedagens"]]
    confere("responde 200 com 8 hospedagens", codigo == 200 and len(precos) == 8)
    confere("ordenadas pelo preço", precos == sorted(precos))
    confere("a mais barata custa 600", precos[0] == 600)
    confere("não é resultado parcial", dados["parcial"] is False)
    confere("consulta concorrente (menos que a soma dos atrasos)", dados["tempo_total_ms"] < 350)

    print("\n--- pesquisa inválida ---")
    for troca in ({"hospedes": "0"}, {"checkin": "31/02/2026"}, {"destino": " "},
                  {"checkout": "10/12/2026"}):
        confere(f"recusa {troca}", pesquisar(backend, **troca)[0] == 400)

    print("\n--- timeout ---")
    mudar(d, atraso=3)
    _, dados = pesquisar(backend)
    f = por_fonte(dados)
    confere("D dá timeout", f["D"]["status"] == "timeout")
    confere("D foi tentado 2 vezes", f["D"]["tentativas"] == 2)
    confere("resultado parcial com 6 hospedagens",
            dados["parcial"] is True and len(dados["hospedagens"]) == 6)
    confere("não esperou os 3 s do atraso em cada tentativa", dados["tempo_total_ms"] < 3000)
    mudar(d, atraso=0.1)
    pesquisar(backend)  # sucesso zera a contagem do D

    print("\n--- retry ---")
    mudar(a, falhas_proximas=1)
    _, dados = pesquisar(backend)
    f = por_fonte(dados)
    confere("A falha uma vez e a nova tentativa dá certo",
            f["A"]["status"] == "sucesso" and f["A"]["tentativas"] == 2)

    print("\n--- disjuntor ---")
    mudar(c, indisponivel=True)
    estados = [por_fonte(pesquisar(backend)[1])["C"]["circuito"] for _ in range(3)]
    confere("abre só na terceira falha seguida", estados == ["fechado", "fechado", "aberto"])
    _, dados = pesquisar(backend)
    f = por_fonte(dados)
    confere("aberto: não chama o C",
            f["C"]["status"] == "circuito_aberto" and f["C"]["tentativas"] == 0)
    confere("os outros três continuam respondendo", len(dados["hospedagens"]) == 6)

    time.sleep(2.1)
    f = por_fonte(pesquisar(backend)[1])
    confere("depois do tempo, testa uma vez só e reabre",
            f["C"]["tentativas"] == 1 and f["C"]["circuito"] == "aberto")
    confere("a chamada é marcada como teste do disjuntor", f["C"]["teste_disjuntor"] is True)

    mudar(c, indisponivel=False)
    f = por_fonte(pesquisar(backend)[1])
    confere("recuperado, mas ainda bloqueado até o tempo passar", f["C"]["status"] == "circuito_aberto")
    time.sleep(2.1)
    _, dados = pesquisar(backend)
    f = por_fonte(dados)
    confere("teste dá certo e o circuito fecha",
            f["C"]["status"] == "sucesso" and f["C"]["circuito"] == "fechado")
    confere("voltam as 8 hospedagens sem reiniciar", len(dados["hospedagens"]) == 8)

    print("\n--- serviço desligado de verdade ---")
    fornecedores["B"][0].shutdown()
    fornecedores["B"][0].server_close()
    _, dados = pesquisar(backend)
    confere("B aparece como indisponível ou timeout",
            por_fonte(dados)["B"]["status"] in ("indisponivel", "timeout"))
    confere("continua com 6 hospedagens", len(dados["hospedagens"]) == 6)

    print("\n--- todos fora ---")
    for endereco in (a, c, d):
        mudar(endereco, indisponivel=True)
    codigo, dados = pesquisar(backend)
    confere("responde sem quebrar, com lista vazia",
            codigo == 200 and dados["status"] == "erro" and dados["hospedagens"] == [])

    print("\n--- registro ---")
    with open(arquivo, encoding="utf-8-sig", newline="") as origem:
        linhas = list(csv.DictReader(origem, delimiter=";"))
    confere("uma linha por fornecedor em cada pesquisa válida", len(linhas) % 4 == 0 and linhas)
    confere("registrou timeout, nova tentativa e bloqueio",
            any(l["houve_timeout"] == "sim" for l in linhas)
            and any(l["novas_tentativas"] == "1" for l in linhas)
            and any(l["status"] == "circuito_aberto" for l in linhas))
    confere("registrou o erro mesmo quando a nova tentativa deu certo",
            any(l["status"] == "sucesso" and l["novas_tentativas"] == "1" and "503" in l["erro"]
                for l in linhas))

    print("\n--- disjuntor com pesquisas simultâneas ---")
    agora = [0.0]
    disjuntor = Disjuntor(3, 15, relogio=lambda: agora[0])
    estado = lambda: disjuntor.situacao()["estado"]
    for _ in range(3):
        disjuntor.registrar_falha()
    disjuntor.registrar_sucesso()  # pesquisa antiga que só agora terminou
    confere("sucesso atrasado não fecha o circuito aberto", estado() == "aberto")
    agora[0] = 15
    disjuntor.permitir()  # libera o teste
    disjuntor.registrar_falha()
    confere("falha atrasada não derruba o teste em andamento", estado() == "meio_aberto")
    disjuntor.registrar_sucesso()
    confere("sucesso atrasado não vale como teste", estado() == "meio_aberto")
    disjuntor.registrar_sucesso(teste=True)
    confere("o sucesso do próprio teste fecha o circuito", estado() == "fechado")

    print(f"\n{total - falhas} de {total} verificações OK")
    sys.exit(1 if falhas else 0)


if __name__ == "__main__":
    main()
