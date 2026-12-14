# Circuit Breaker (disjuntor) de um fornecedor.
#
# fechado      -> funcionamento normal, as chamadas passam
# aberto       -> muitas falhas seguidas, as chamadas são bloqueadas por um tempo
# meio_aberto  -> o tempo passou, uma única chamada de teste é liberada

import threading
import time

FECHADO = "fechado"
ABERTO = "aberto"
MEIO_ABERTO = "meio_aberto"


class Disjuntor:
    def __init__(self, limite_falhas, tempo_aberto, relogio=time.monotonic):
        self.limite_falhas = limite_falhas
        self.tempo_aberto = tempo_aberto
        self._relogio = relogio
        self._trava = threading.Lock()
        self._estado = FECHADO
        self._falhas = 0
        self._aberto_em = 0.0

    def permitir(self):
        """Diz se uma chamada pode ser feita: "normal", "teste" ou None (bloqueada)."""
        with self._trava:
            if self._estado == FECHADO:
                return "normal"
            if self._estado == ABERTO and self._relogio() - self._aberto_em >= self.tempo_aberto:
                self._estado = MEIO_ABERTO
                return "teste"
            # aberto ainda dentro do tempo, ou já existe um teste em andamento
            return None

    # Com o circuito aberto ou em teste, só vale o resultado da chamada de teste:
    # o de uma pesquisa antiga, que terminou atrasada, é ignorado.

    def registrar_sucesso(self, teste=False):
        with self._trava:
            if self._estado != FECHADO and not teste:
                return
            self._estado = FECHADO
            self._falhas = 0

    def registrar_falha(self, teste=False):
        with self._trava:
            if self._estado != FECHADO and not teste:
                return
            self._falhas += 1
            # no meio aberto, uma falha no teste já abre de novo
            if self._estado == MEIO_ABERTO or self._falhas >= self.limite_falhas:
                self._estado = ABERTO
                self._aberto_em = self._relogio()

    def situacao(self):
        with self._trava:
            restante = 0.0
            if self._estado == ABERTO:
                restante = max(0.0, self.tempo_aberto - (self._relogio() - self._aberto_em))
            return {
                "estado": self._estado,
                "segundos_para_testar": round(restante, 1),
            }
