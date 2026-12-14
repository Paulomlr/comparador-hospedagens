# Mecanismos de tolerância a falhas

Os valores estão no começo de `backend/app.py`.

## Timeout: 3 segundos por tentativa

O fornecedor mais lento em funcionamento normal (D) leva 2 segundos. Com 3 segundos há 1 segundo de folga, e o usuário não fica esperando um serviço travado. Com uma nova tentativa, o pior caso de um fornecedor é de cerca de 6,5 segundos (3 + 0,5 + 3).

## Retry: no máximo 2 tentativas, com 0,5 s de intervalo

| Situação | Tenta de novo? | Motivo |
|---|---|---|
| Timeout | Sim | pode ser uma demora passageira |
| Falha de conexão | Sim | o serviço pode estar reiniciando |
| HTTP 5xx | Sim | erro do servidor, pode ser temporário |
| HTTP 4xx | Não | o pedido foi recusado e seria recusado de novo |
| Resposta fora do formato | Não | repetir não corrige o formato |

Foram escolhidas só duas tentativas para não dobrar a espera várias vezes. Não há tentativas infinitas.

## Circuit Breaker: abre com 3 falhas, testa depois de 15 s

A contagem é por pesquisa: uma pesquisa em que as duas tentativas falharam conta como uma falha. Três falhas seguidas abrem o circuito. Depois de 15 segundos, a próxima pesquisa faz uma única chamada de teste. O tempo de 15 segundos foi escolhido para dar para mostrar o ciclo completo na apresentação; em um sistema real seria ajustado ao tempo que o serviço costuma levar para voltar. O diagrama está em [modelagem.md](modelagem.md).

Com o circuito aberto ou em teste, só o resultado da chamada de teste muda o estado. O de uma pesquisa feita antes da abertura, que termine depois, é ignorado.

## Indisponibilidade e resultados parciais

Os quatro fornecedores são consultados ao mesmo tempo, cada um em uma thread. A falha de um não cancela os outros. A resposta leva as hospedagens recebidas e a situação de cada fornecedor, e a tela avisa quais ficaram sem resposta.

## Registro de falhas

A cada pesquisa o backend grava uma linha por fornecedor em `backend/registro_falhas.csv`: data e hora, pesquisa, destino, serviço, status, tempo de resposta, tentativas, novas tentativas, se houve timeout, erro, estado do circuito, disponibilidade, tempo total e se foi teste do disjuntor. A coluna de erro guarda o que falhou em cada tentativa, mesmo quando a nova tentativa dá certo.

## Limitações

- O backend é um só: se ele parar, a aplicação para.
- O estado dos disjuntores fica na memória e se perde quando o backend reinicia.
- Os endpoints de simulação não têm autenticação.
- É usado o servidor de desenvolvimento do Flask.
