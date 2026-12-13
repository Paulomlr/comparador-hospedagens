# Backend do comparador (API REST). Recebe a pesquisa do frontend, consulta os
# fornecedores ao mesmo tempo, junta e ordena os resultados.
# Uso: python app.py

import os
import time
import uuid
from concurrent.futures import ThreadPoolExecutor
from datetime import datetime

from flask import Flask, jsonify, request

from consulta import consultar_fornecedor
from disjuntor import Disjuntor
from registro import Registro

HOST = "127.0.0.1"
PORTA = 8080

FORNECEDORES = [
    ("Fornecedor A", "http://127.0.0.1:6001"),
    ("Fornecedor B", "http://127.0.0.1:6002"),
    ("Fornecedor C", "http://127.0.0.1:6003"),
    ("Fornecedor D", "http://127.0.0.1:6004"),
]

TIMEOUT = 3           # segundos por tentativa (o fornecedor normal mais lento leva 2 s)
MAX_TENTATIVAS = 2    # a original mais uma nova tentativa
INTERVALO = 0.5       # segundos entre as tentativas
LIMITE_FALHAS = 3     # pesquisas seguidas com falha para abrir o disjuntor
TEMPO_ABERTO = 15     # segundos bloqueado antes de testar de novo

# endereços de onde o frontend pode chamar a API
ORIGENS_PERMITIDAS = {"http://127.0.0.1:8000", "http://localhost:8000"}

ARQUIVO_REGISTRO = os.environ.get("REGISTRO_FALHAS") or os.path.join(
    os.path.dirname(os.path.abspath(__file__)), "registro_falhas.csv")


def validar_pesquisa(args):
    """Devolve a mensagem de erro, ou None se a pesquisa for válida."""
    if args.get("destino", "").strip() == "":
        return "destino inválido"
    hospedes = args.get("hospedes", "")
    if not hospedes.isdecimal() or int(hospedes) < 1:
        return "hospedes deve ser um número inteiro maior ou igual a 1"
    try:
        checkin = datetime.strptime(args.get("checkin", ""), "%d/%m/%Y")
        checkout = datetime.strptime(args.get("checkout", ""), "%d/%m/%Y")
    except ValueError:
        return "data inválida (use DD/MM/AAAA)"
    if checkout <= checkin:
        return "checkout deve ser depois do checkin"
    return None


def consolidar(resultados):
    hospedagens = []
    for r in resultados:
        for h in r["hospedagens"]:
            hospedagens.append({**h, "fonte": r["fonte"]})
    # menor preço total primeiro; no empate, mais estrelas
    hospedagens.sort(key=lambda h: (h["preco_total"], -h["estrelas"]))
    return hospedagens


def criar_app(fornecedores=FORNECEDORES, timeout=TIMEOUT, max_tentativas=MAX_TENTATIVAS,
              intervalo=INTERVALO, limite_falhas=LIMITE_FALHAS, tempo_aberto=TEMPO_ABERTO,
              arquivo_registro=ARQUIVO_REGISTRO):
    app = Flask(__name__)
    disjuntores = {nome: Disjuntor(limite_falhas, tempo_aberto) for nome, _ in fornecedores}
    registro = Registro(arquivo_registro)

    @app.after_request
    def permitir_frontend(resposta):
        origem = request.headers.get("Origin")
        if origem in ORIGENS_PERMITIDAS:
            resposta.headers["Access-Control-Allow-Origin"] = origem
        return resposta

    @app.get("/api/pesquisa")
    def pesquisar():
        mensagem = validar_pesquisa(request.args)
        if mensagem:
            return jsonify({"status": "erro", "mensagem": mensagem}), 400

        parametros = {campo: request.args[campo]
                      for campo in ("destino", "checkin", "checkout", "hospedes")}
        inicio = time.perf_counter()

        def consultar(fornecedor):
            nome, endereco = fornecedor
            return consultar_fornecedor(nome, endereco + "/api/hospedagens", parametros,
                                        disjuntores[nome], timeout, max_tentativas, intervalo)

        # uma thread por fornecedor; map devolve os resultados na ordem da lista
        with ThreadPoolExecutor(max_workers=len(fornecedores)) as executor:
            resultados = list(executor.map(consultar, fornecedores))

        total_ms = round((time.perf_counter() - inicio) * 1000)
        hospedagens = consolidar(resultados)

        try:
            registro.gravar(uuid.uuid4().hex[:8], parametros["destino"], resultados, total_ms)
        except OSError as erro:
            print(f"Não foi possível gravar o registro: {erro}", flush=True)

        resumo = ", ".join(
            f"{r['fonte'][-1]}={r['status']}" + (" (teste do disjuntor)" if r["teste_disjuntor"] else "")
            for r in resultados)
        print(f"[backend] {parametros['destino']}: {resumo} ({total_ms} ms)", flush=True)

        ok = sum(1 for r in resultados if r["status"] == "sucesso")
        return jsonify({
            "status": "sucesso" if ok else "erro",
            "parcial": 0 < ok < len(resultados),
            "tempo_total_ms": total_ms,
            "hospedagens": hospedagens,
            "fornecedores": [
                {campo: r[campo] for campo in
                 ("fonte", "status", "mensagem", "tempo_ms", "tentativas",
                  "circuito", "segundos_para_testar", "teste_disjuntor")}
                for r in resultados
            ],
        })

    return app


if __name__ == "__main__":
    print(f"Backend na porta {PORTA}...", flush=True)
    criar_app().run(host=HOST, port=PORTA, threaded=True)
