# Resultados dos experimentos

Tempos em segundos. Gerado por `graficos.py` a partir dos CSVs desta pasta.

## Experimento 1: funcionamento normal (10 repetições)

| Medida | Média | Mínimo | Máximo |
|---|---|---|---|
| Fornecedor A | 0,51 | 0,51 | 0,51 |
| Fornecedor B | 1,01 | 1,01 | 1,02 |
| Fornecedor C | 1,51 | 1,51 | 1,53 |
| Fornecedor D | 2,01 | 2,01 | 2,03 |
| Total no backend | 2,02 | 2,01 | 2,04 |
| Visto pelo cliente | 2,04 | 2,03 | 2,07 |

Resultados recebidos em cada pesquisa: 8.

## Experimento 2: latência (média de cada condição)

| Atraso em | Atraso (s) | Total | Status do D | Tentativas do D | Resultados |
|---|---|---|---|---|---|
| um fornecedor (D) | 0,5 | 1,52 | sucesso | 1 | 8 |
| um fornecedor (D) | 1 | 1,51 | sucesso | 1 | 8 |
| um fornecedor (D) | 2 | 2,03 | sucesso | 1 | 8 |
| um fornecedor (D) | 2,5 | 2,52 | sucesso | 1 | 8 |
| um fornecedor (D) | 4 | 6,55 | timeout | 2 | 6 |
| um fornecedor (D) | 8 | 6,56 | timeout | 2 | 6 |
| os quatro fornecedores | 0,5 | 0,53 | sucesso | 1 | 8 |
| os quatro fornecedores | 1 | 1,03 | sucesso | 1 | 8 |
| os quatro fornecedores | 2 | 2,02 | sucesso | 1 | 8 |
| os quatro fornecedores | 2,5 | 2,52 | sucesso | 1 | 8 |
| os quatro fornecedores | 4 | 6,55 | timeout | 2 | 0 |

## Experimento 3: fornecedor C derrubado durante a consulta

| Repetição | Total | Status do C | Tentativas | Resultados | Parcial |
|---|---|---|---|---|---|
| 1 | 3,04 | indisponivel | 2 | 6 | sim |
| 2 | 3,02 | indisponivel | 2 | 6 | sim |
| 3 | 3,03 | indisponivel | 2 | 6 | sim |
| 4 | 3,04 | indisponivel | 2 | 6 | sim |
| 5 | 3,03 | indisponivel | 2 | 6 | sim |

## Experimento 4: falhas recorrentes e disjuntor

| Pesquisa | Situação | Total | Status do C | Tentativas | Circuito depois | Teste | Resultados |
|---|---|---|---|---|---|---|---|
| 1 | C ligado | 2,01 | sucesso | 1 | fechado | nao | 8 |
| 2 | C ligado | 2,02 | sucesso | 1 | fechado | nao | 8 |
| 3 | C desligado | 4,58 | indisponivel | 2 | fechado | nao | 6 |
| 4 | C desligado | 4,60 | indisponivel | 2 | fechado | nao | 6 |
| 5 | C desligado | 4,58 | indisponivel | 2 | aberto | nao | 6 |
| 6 | C desligado | 2,02 | circuito_aberto | 0 | aberto | nao | 6 |
| 7 | C desligado | 2,02 | circuito_aberto | 0 | aberto | nao | 6 |
| 8 | C desligado, após 15 s | 2,05 | indisponivel | 1 | aberto | sim | 6 |
| 9 | C desligado | 2,02 | circuito_aberto | 0 | aberto | nao | 6 |
| 10 | C religado | 2,02 | circuito_aberto | 0 | aberto | nao | 6 |
| 11 | C religado, após 15 s | 2,02 | sucesso | 1 | fechado | sim | 8 |
| 12 | C religado | 2,02 | sucesso | 1 | fechado | nao | 8 |

## Experimento 5: múltiplas requisições simultâneas

| Simultâneas | Mínimo | Média | Máximo | Respostas completas |
|---|---|---|---|---|
| 1 | 2,04 | 2,06 | 2,07 | 3 de 3 |
| 5 | 2,05 | 2,06 | 2,08 | 15 de 15 |
| 10 | 2,05 | 2,08 | 2,10 | 30 de 30 |
| 20 | 2,08 | 2,15 | 2,17 | 60 de 60 |
| 50 | 2,11 | 2,27 | 2,35 | 150 de 150 |

## Experimento 6: recuperação sem reiniciar o backend

| Repetição | B desligado | Resultados | B religado | Resultados | Total depois |
|---|---|---|---|---|---|
| 1 | indisponivel | 6 | sucesso | 8 | 2,04 |
| 2 | indisponivel | 6 | sucesso | 8 | 2,02 |
| 3 | indisponivel | 6 | sucesso | 8 | 2,02 |
| 4 | indisponivel | 6 | sucesso | 8 | 2,02 |
| 5 | indisponivel | 6 | sucesso | 8 | 2,04 |
