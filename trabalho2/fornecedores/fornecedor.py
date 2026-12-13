# Fornecedor de hospedagens (serviço REST/JSON).
# Uso: python fornecedor.py <letra A-D> <porta> [atraso em segundos]
# Exemplo: python fornecedor.py A 6001 0.5

import sys
import threading
import time
import unicodedata
from datetime import datetime

from flask import Flask, jsonify, request

from dados_fornecedores import BASE

HOST = "127.0.0.1"
ORIGENS_SIMULADOR = {"http://127.0.0.1:8000", "http://localhost:8000"}


def normalizar(texto):
    decomposto = unicodedata.normalize("NFD", texto)
    sem_acento = "".join(c for c in decomposto if unicodedata.category(c) != "Mn")
    return sem_acento.strip().lower()


def criar_app(letra, atraso_inicial=0.0):
    app = Flask(__name__)
    servico = f"Fornecedor {letra}"

    # condições de falha que podem ser mudadas durante os testes (sem reiniciar)
    estado = {"atraso": atraso_inicial, "indisponivel": False, "falhas_proximas": 0}
    trava = threading.Lock()

    def erro(codigo, mensagem):
        return jsonify({"servico": servico, "status": "erro", "mensagem": mensagem}), codigo

    @app.after_request
    def permitir_simulador(resposta):
        # deixa a página do simulador de falhas chamar os endpoints /admin
        origem = request.headers.get("Origin")
        if request.path.startswith("/admin/") and origem in ORIGENS_SIMULADOR:
            resposta.headers["Access-Control-Allow-Origin"] = origem
            resposta.headers["Access-Control-Allow-Headers"] = "Content-Type"
        return resposta

    @app.get("/api/hospedagens")
    def consultar():
        # copia o estado de uma vez, para o pedido usar valores consistentes
        with trava:
            atraso = estado["atraso"]
            indisponivel = estado["indisponivel"]
            falhar = estado["falhas_proximas"] > 0
            if falhar:
                estado["falhas_proximas"] -= 1

        if indisponivel:
            return erro(503, "serviço indisponível")
        if falhar:
            return erro(503, "falha temporária simulada")

        destino = request.args.get("destino", "")
        if destino.strip() == "":
            return erro(400, "destino inválido")

        hospedes = request.args.get("hospedes", "")
        if not hospedes.isdecimal() or int(hospedes) < 1:
            return erro(400, "hospedes deve ser um número inteiro maior ou igual a 1")

        try:
            checkin = datetime.strptime(request.args.get("checkin", ""), "%d/%m/%Y")
            checkout = datetime.strptime(request.args.get("checkout", ""), "%d/%m/%Y")
        except ValueError:
            return erro(400, "data inválida (use DD/MM/AAAA)")

        noites = (checkout - checkin).days
        if noites < 1:
            return erro(400, "checkout deve ser depois do checkin")

        # simula a demora do fornecedor para responder
        time.sleep(atraso)

        hospedagens = []
        for nome, tipo, estrelas, preco_diaria in BASE[letra].get(normalizar(destino), []):
            hospedagens.append({
                "nome": nome,
                "tipo": tipo,
                "estrelas": estrelas,
                "preco_diaria": preco_diaria,
                "preco_total": round(preco_diaria * noites, 2),
            })
        return jsonify({"servico": servico, "status": "sucesso", "hospedagens": hospedagens})

    # --- controle das falhas simuladas (continua respondendo mesmo "indisponível") ---

    @app.get("/admin/estado")
    def ver_estado():
        with trava:
            return jsonify({"servico": servico, **estado})

    @app.post("/admin/estado")
    def mudar_estado():
        dados = request.get_json(silent=True)
        if not isinstance(dados, dict):
            return erro(400, "envie um JSON com os campos a mudar")

        novo = {}
        if "atraso" in dados:
            atraso = dados["atraso"]
            if isinstance(atraso, bool) or not isinstance(atraso, (int, float)) or not 0 <= atraso <= 60:
                return erro(400, "atraso deve ser um número entre 0 e 60 segundos")
            novo["atraso"] = float(atraso)
        if "indisponivel" in dados:
            if not isinstance(dados["indisponivel"], bool):
                return erro(400, "indisponivel deve ser true ou false")
            novo["indisponivel"] = dados["indisponivel"]
        if "falhas_proximas" in dados:
            n = dados["falhas_proximas"]
            if isinstance(n, bool) or not isinstance(n, int) or n < 0:
                return erro(400, "falhas_proximas deve ser um inteiro maior ou igual a 0")
            novo["falhas_proximas"] = n

        with trava:
            estado.update(novo)
            return jsonify({"servico": servico, **estado})

    @app.post("/admin/normal")
    def voltar_ao_normal():
        with trava:
            estado.update({"atraso": atraso_inicial, "indisponivel": False, "falhas_proximas": 0})
            return jsonify({"servico": servico, **estado})

    return app


def main():
    if len(sys.argv) < 3 or len(sys.argv) > 4:
        print("Uso: python fornecedor.py <letra A-D> <porta> [atraso em segundos]")
        sys.exit(1)

    letra = sys.argv[1].upper()
    if letra not in BASE:
        print("A letra deve ser A, B, C ou D.")
        sys.exit(1)

    try:
        porta = int(sys.argv[2])
        atraso = float(sys.argv[3]) if len(sys.argv) == 4 else 0.0
    except ValueError:
        print("A porta deve ser um número inteiro e o atraso um número (ex.: 0.5).")
        sys.exit(1)
    if not 1 <= porta <= 65535:
        print("A porta deve estar entre 1 e 65535.")
        sys.exit(1)
    if not 0 <= atraso <= 60:
        print("O atraso deve estar entre 0 e 60 segundos.")
        sys.exit(1)

    print(f"Fornecedor {letra} na porta {porta} (atraso de {atraso} s)...", flush=True)
    criar_app(letra, atraso).run(host=HOST, port=porta, threaded=True)


if __name__ == "__main__":
    main()
