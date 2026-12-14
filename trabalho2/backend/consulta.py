# Consulta a um fornecedor, com timeout, nova tentativa (retry) e disjuntor.

import time

import requests


def hospedagens_validas(hospedagens):
    if not isinstance(hospedagens, list):
        return False
    for h in hospedagens:
        if not isinstance(h, dict):
            return False
        if not isinstance(h.get("nome"), str) or not isinstance(h.get("tipo"), str):
            return False
        for campo in ("estrelas", "preco_diaria", "preco_total"):
            valor = h.get(campo)
            if isinstance(valor, bool) or not isinstance(valor, (int, float)):
                return False
    return True


def tentar_uma_vez(url, parametros, timeout):
    """Faz uma chamada HTTP. Devolve (status, hospedagens, mensagem, pode_repetir)."""
    try:
        with requests.Session() as sessao:
            sessao.trust_env = False  # não usar proxy do sistema em chamadas locais
            resposta = sessao.get(url, params=parametros, timeout=timeout)
    except requests.Timeout:
        return "timeout", [], "não respondeu dentro do tempo limite", True
    except requests.ConnectionError:
        return "indisponivel", [], "não foi possível conectar", True
    except requests.RequestException:
        return "erro", [], "falha na comunicação", True

    if resposta.status_code >= 500:
        return "indisponivel", [], f"serviço respondeu HTTP {resposta.status_code}", True

    try:
        dados = resposta.json()
    except ValueError:
        return "erro", [], "resposta não é um JSON válido", False

    if resposta.status_code != 200:
        # o pedido foi recusado; repetir daria o mesmo resultado
        mensagem = dados.get("mensagem") if isinstance(dados, dict) else None
        return "recusado", [], mensagem or f"HTTP {resposta.status_code}", False

    if not isinstance(dados, dict) or not hospedagens_validas(dados.get("hospedagens")):
        return "erro", [], "resposta fora do formato esperado", False

    return "sucesso", dados["hospedagens"], "", False


def consultar_fornecedor(nome, url, parametros, disjuntor, timeout, max_tentativas, intervalo):
    """Consulta um fornecedor e devolve um resumo do que aconteceu."""
    inicio = time.perf_counter()
    permissao = disjuntor.permitir()
    teste = permissao == "teste"
    tentativas, falhas, erros = 0, [], []

    if permissao is None:
        status, hospedagens, mensagem = "circuito_aberto", [], "chamada bloqueada pelo disjuntor"
    else:
        # a chamada de teste do disjuntor é feita uma única vez
        limite = 1 if teste else max_tentativas
        try:
            while True:
                tentativas += 1
                status, hospedagens, mensagem, pode_repetir = tentar_uma_vez(url, parametros, timeout)
                if status != "sucesso":
                    falhas.append(status)
                    erros.append(mensagem)
                if not pode_repetir or tentativas >= limite:
                    break
                time.sleep(intervalo)
        except Exception:
            disjuntor.registrar_falha(teste)  # não deixar o teste do disjuntor preso
            raise

        # "recusado" significa que o serviço está no ar, só não aceitou o pedido
        if status in ("sucesso", "recusado"):
            disjuntor.registrar_sucesso(teste)
        else:
            disjuntor.registrar_falha(teste)

    situacao = disjuntor.situacao()
    return {
        "fonte": nome,
        "status": status,
        "mensagem": mensagem,
        "tempo_ms": round((time.perf_counter() - inicio) * 1000),
        "tentativas": tentativas,
        "teste_disjuntor": teste,
        "falhas": falhas,
        "erros": erros,
        "circuito": situacao["estado"],
        "segundos_para_testar": situacao["segundos_para_testar"],
        "hospedagens": hospedagens,
    }
