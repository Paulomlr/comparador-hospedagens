# Relatório experimental

Os experimentos são feitos pelo script `experimentos.py`, que sobe os quatro fornecedores e o backend como processos separados. As tabelas completas estão em [resultados.md](resultados.md) e as medições brutas nos arquivos CSV desta pasta. O registro de falhas gerado pelo backend durante a execução é o `registro_experimentos.csv`.

Todos os processos rodaram na mesma máquina (Windows) e os atrasos são simulados. O backend é reiniciado no começo de cada experimento e, nos experimentos 2, 3, 5 e 6, também a cada repetição, para os disjuntores começarem fechados.

Atrasos normais: A 0,5 s, B 1 s, C 1,5 s e D 2 s. Backend: timeout de 3 s por tentativa, uma nova tentativa após 0,5 s, disjuntor abre com 3 pesquisas seguidas com falha e testa de novo depois de 15 s. A pesquisa usada é sempre Rio de Janeiro, de 20 a 25/12/2026, 2 hóspedes.

## 1. Funcionamento normal

**Como foi feito:** uma pesquisa de aquecimento (descartada) e 10 pesquisas com os quatro fornecedores ligados.

| Medida | Tempo médio |
|---|---|
| Fornecedor A | 0,51 s |
| Fornecedor B | 1,01 s |
| Fornecedor C | 1,51 s |
| Fornecedor D | 2,01 s |
| Total no backend | 2,02 s |

![Experimento 1](grafico_1_normal.png)

**Análise:** o tempo total é praticamente o do fornecedor mais lento, porque as consultas são feitas ao mesmo tempo. A soma dos quatro tempos seria cerca de 5 s. As 10 repetições variaram pouco (2,01 a 2,04 s) e todas trouxeram 8 hospedagens.

## 2. Latência

**Como foi feito:** primeiro só o D recebeu atrasos de 0,5, 1, 2, 2,5, 4 e 8 s. Depois os quatro receberam o mesmo atraso (0,5, 1, 2, 2,5 e 4 s). São 3 repetições por condição.

| Atraso (s) | Total com atraso só no D | Total com atraso nos quatro |
|---|---|---|
| 0,5 | 1,52 s | 0,53 s |
| 1 | 1,51 s | 1,03 s |
| 2 | 2,03 s | 2,02 s |
| 2,5 | 2,52 s | 2,52 s |
| 4 | 6,55 s (D perdido) | 6,55 s (nenhum resultado) |
| 8 | 6,56 s (D perdido) | não testado |

![Experimento 2](grafico_2_latencia.png)

**Análise:** abaixo do timeout, o tempo total acompanha o fornecedor mais lento. Com o D em 0,5 ou 1 s, o total fica em 1,5 s porque o C passa a ser o mais lento. Acima do timeout, o total fica em 6,55 s tanto com 4 s quanto com 8 s: duas tentativas de 3 s mais o intervalo de 0,5 s. O timeout limita a espera, mas os resultados do fornecedor lento são perdidos. A nova tentativa quase dobra a espera quando o fornecedor continua lento, então ela só ajuda em falhas passageiras.

## 3. Serviço indisponível durante a consulta

**Como foi feito:** o processo do Fornecedor C foi encerrado 0,5 s depois do início da pesquisa. 5 repetições.

| Repetições | Total | Situação do C | Tentativas | Resultados |
|---|---|---|---|---|
| 5 de 5 | 3,02 a 3,04 s | indisponível | 2 | 6 (parcial) |

**Análise:** a aplicação continuou funcionando, os outros três responderam e a falha foi registrada. Os 3 s vêm da primeira tentativa, que falha quando o processo morre (0,5 s), do intervalo (0,5 s) e da segunda conexão, que levou cerca de 2 s para ser recusada.

## 4. Falhas recorrentes e Circuit Breaker

**Como foi feito:** 2 pesquisas com o C ligado, 5 com ele desligado, mais 2 depois de 15 s, o C é religado e são feitas mais 3 pesquisas (a segunda depois de 15 s).

| Pesquisa | Situação | Total | C | Circuito depois |
|---|---|---|---|---|
| 1 e 2 | C ligado | 2,0 s | respondeu | fechado |
| 3 e 4 | C desligado | 4,6 s | falhou | fechado |
| 5 | C desligado | 4,6 s | falhou | aberto |
| 6 e 7 | C desligado | 2,0 s | bloqueado | aberto |
| 8 | teste após 15 s | 2,0 s | falhou | aberto |
| 9 | C desligado | 2,0 s | bloqueado | aberto |
| 10 | C religado | 2,0 s | bloqueado | aberto |
| 11 | teste após 15 s | 2,0 s | respondeu | fechado |
| 12 | C religado | 2,0 s | respondeu | fechado |

![Experimento 4](grafico_3_disjuntor.png)

**Análise:** com o C desligado, a pesquisa passou de 2 s para 4,6 s, porque no Windows uma conexão recusada levou cerca de 2 s para falhar e há duas tentativas. Não testamos em outro sistema operacional. Na terceira falha seguida o disjuntor abriu e o tempo voltou a 2 s. O custo do mecanismo aparece na pesquisa 10: o C já estava ligado, mas continuou bloqueado até o tempo passar.

## 5. Múltiplas requisições simultâneas

**Como foi feito:** 1, 5, 10, 20 e 50 pesquisas disparadas ao mesmo tempo, 3 vezes cada. O tempo é o visto pelo cliente.

| Simultâneas | Média | Máximo | Respostas completas |
|---|---|---|---|
| 1 | 2,06 s | 2,07 s | 3 de 3 |
| 5 | 2,06 s | 2,08 s | 15 de 15 |
| 10 | 2,08 s | 2,10 s | 30 de 30 |
| 20 | 2,15 s | 2,17 s | 60 de 60 |
| 50 | 2,27 s | 2,35 s | 150 de 150 |

![Experimento 5](grafico_4_simultaneas.png)

**Análise:** todas as 258 pesquisas receberam as 8 hospedagens e o tempo médio subiu pouco. Não testamos acima de 50, então não sabemos onde o sistema começaria a piorar muito.

## 6. Recuperação do serviço

**Como foi feito:** o Fornecedor B é desligado, é feita uma pesquisa, ele é religado e é feita outra, sem reiniciar o backend. 5 repetições.

| Momento | Situação do B | Resultados |
|---|---|---|
| B desligado | indisponível (5 de 5) | 6 |
| B religado | respondeu (5 de 5) | 8, em cerca de 2 s |

**Análise:** a pesquisa seguinte já voltou completa. Isso vale quando o disjuntor ainda está fechado. Se ele já abriu, a volta depende dos 15 s, como no experimento 4.

## Comparação dos tempos

| Situação | Tempo total |
|---|---|
| Tudo normal | 2,0 s |
| Um fornecedor com atraso acima do timeout | 6,5 s |
| Fornecedor derrubado durante a consulta | 3,0 s |
| Fornecedor desligado, circuito fechado | 4,6 s |
| Fornecedor desligado, circuito aberto | 2,0 s |

## Recuperação e conclusões

- A nova tentativa serve para falhas passageiras. Contra um serviço que continua lento ou desligado, ela só aumenta a espera.
- O disjuntor evita essa espera depois de algumas falhas, mas atrasa a volta do serviço em até 15 s.
- O timeout impede que um serviço lento prenda a resposta, ao custo de perder os resultados dele.
- A falha de um fornecedor não derrubou a aplicação: o usuário recebeu os outros resultados e o aviso de quem não respondeu.
- Tolerar falhas de fornecedores não torna o sistema inteiro tolerante: o backend continua sendo um ponto único de falha, e nada foi testado em máquinas separadas.
