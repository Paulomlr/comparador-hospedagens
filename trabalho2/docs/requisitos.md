# Documento de Requisitos - Comparador de Hospedagens (Trabalho 2)

Disciplina: Sistemas Distribuídos
Tema 4: Comparador de Hospedagens

## 1. Descrição do problema

Quem procura hospedagem precisa consultar vários fornecedores para comparar preços. No Trabalho 1 isso foi resolvido com um agregador que consulta os fornecedores ao mesmo tempo, usado pelo terminal e com sockets TCP.

Em um sistema distribuído, porém, qualquer fornecedor pode demorar, ficar fora do ar ou falhar por um instante. Sem tratamento, um único fornecedor com problema atrasa ou derruba a pesquisa inteira. Além disso, o usuário precisa de uma interface mais fácil de usar do que o terminal.

## 2. Objetivo do sistema

Evoluir o comparador do Trabalho 1 para uma aplicação Web distribuída: o usuário pesquisa pelo navegador, o backend consulta quatro fornecedores independentes por API REST com JSON, ordena os resultados pelo valor, destaca a opção mais econômica e continua funcionando quando algum fornecedor falha.

## 3. Escopo

O sistema contém:

- um frontend Web, onde o usuário informa a pesquisa e vê os resultados;
- um backend, que valida a pesquisa, consulta os fornecedores e devolve o resultado consolidado;
- quatro fornecedores independentes, com dados de hospedagem simulados;
- tratamento de falhas: tempo limite, nova tentativa, Circuit Breaker e resultados parciais;
- registro das consultas e das falhas;
- um simulador de falhas para os testes e a apresentação;
- experimentos de desempenho e de tolerância a falhas.

O sistema não faz reserva, pagamento, cadastro de usuários nem integração com sistemas reais de hospedagem.

## 4. Atores

| Ator | Tipo | Descrição |
|---|---|---|
| Usuário | Primário | Pesquisa hospedagens pela interface Web |
| Testador | Primário | Provoca e desfaz falhas nos fornecedores pelo simulador (usado nos testes e na apresentação) |
| Fornecedor de hospedagem | Secundário | Serviço independente (A, B, C e D) consultado pelo backend |

## 5. Requisitos funcionais

| Código | Requisito |
|---|---|
| RF01 | O sistema deve disponibilizar uma interface Web para pesquisar por destino, datas e número de hóspedes. |
| RF02 | O backend deve validar a pesquisa recebida do frontend e recusar dados inválidos com uma mensagem. |
| RF03 | O backend deve consultar quatro fornecedores independentes usando REST com JSON. |
| RF04 | O backend deve juntar as respostas e ordenar as hospedagens pelo preço total (no empate, mais estrelas primeiro). |
| RF05 | O sistema deve destacar a hospedagem de menor preço. |
| RF06 | O sistema deve identificar os fornecedores que não responderam e informar o motivo na tela. |
| RF07 | O sistema deve mostrar resultados parciais quando algum fornecedor falhar. |
| RF08 | O backend deve fazer uma nova tentativa quando ocorrer uma falha temporária. |
| RF09 | O backend deve bloquear por um tempo as chamadas a um fornecedor com falhas repetidas (Circuit Breaker) e testar a volta dele depois. |
| RF10 | O backend deve registrar, para cada fornecedor consultado, horário, tempo de resposta, timeout, erro, tentativas e disponibilidade. |
| RF11 | Cada fornecedor deve permitir configurar atraso, indisponibilidade e recuperação sem ser reiniciado. |

## 6. Requisitos não funcionais

| Código | Requisito |
|---|---|
| RNF01 | O frontend e o backend devem ser independentes e se comunicar por HTTP. |
| RNF02 | Cada fornecedor deve executar em um processo próprio, com porta própria. |
| RNF03 | A comunicação entre os componentes deve usar REST com JSON. |
| RNF04 | O backend não deve esperar um fornecedor indefinidamente: cada tentativa tem tempo limite de 3 segundos. |
| RNF05 | A falha de um fornecedor não deve interromper a aplicação. |
| RNF06 | Os fornecedores devem ser consultados ao mesmo tempo, para o tempo total ficar próximo do mais lento. |
| RNF07 | O sistema deve permitir repetir os experimentos de desempenho e de falhas por um script. |

## 7. Restrições

- O backend e os fornecedores são feitos em Python, com Flask e `requests`.
- O frontend é feito em HTML, CSS e JavaScript, sem framework.
- Os dados de hospedagem são simulados.
- Os experimentos e a demonstração usam uma única máquina (127.0.0.1), com portas distintas: 8000 (frontend), 8080 (backend) e 6001 a 6004 (fornecedores).
- É usado o servidor de desenvolvimento do Flask.
- Os endpoints de simulação de falhas não têm autenticação.

## 8. Casos de uso

| Código | Caso de uso | Ator | Requisitos |
|---|---|---|---|
| UC01 | Pesquisar hospedagens | Usuário | RF01, RF02 |
| UC02 | Consultar fornecedores | Fornecedor de hospedagem | RF03 |
| UC03 | Visualizar resultados | Usuário | RF04, RF05, RF06, RF07 |
| UC04 | Tratar falha de fornecedor | (estende UC02) | RF08, RF09 |
| UC05 | Registrar tempos e falhas | (incluído em UC01) | RF10 |
| UC06 | Simular falhas | Testador, Fornecedor de hospedagem | RF11 |

O caso de uso UC01 inclui UC02, UC03 e UC05. O UC04 só acontece quando um fornecedor falha. O diagrama está em [modelagem.md](modelagem.md).

## 9. Critérios de aceitação

| Código | Critério |
|---|---|
| CA01 | Com os quatro fornecedores ligados, pesquisar um dos quatro destinos mostra 8 hospedagens ordenadas pelo preço total, com a mais barata destacada (RF01, RF03, RF04, RF05). |
| CA02 | Dados inválidos (hóspedes igual a zero, data inexistente ou check-out antes do check-in) geram mensagem de erro e a aplicação continua funcionando (RF02). |
| CA03 | Com os atrasos normais (0,5 a 2 s), o tempo total fica próximo de 2 s, o do fornecedor mais lento, e não da soma de 5 s (RNF06). |
| CA04 | Com um fornecedor desligado, os resultados dos outros três são mostrados e a tela informa qual não respondeu (RF06, RF07, RNF05). |
| CA05 | Um fornecedor que demora mais de 3 s é registrado como timeout e a pesquisa termina em cerca de 6,5 s, sem esperar por ele indefinidamente (RNF04, RF08). |
| CA06 | Quando um fornecedor falha uma única vez, a nova tentativa obtém o resultado e o erro fica registrado (RF08, RF10). |
| CA07 | Após três pesquisas seguidas com falha, o fornecedor deixa de ser chamado; depois de 15 s há um único teste, e um teste com sucesso fecha o circuito (RF09). |
| CA08 | Um fornecedor religado volta a ser consultado sem reiniciar o backend (RF09, RF11). |
| CA09 | Cada pesquisa válida grava uma linha por fornecedor com horário, tempo de resposta, tentativas, timeout, erro e disponibilidade (RF10). |
| CA10 | Várias pesquisas feitas ao mesmo tempo recebem resultados completos (testado com até 50). |
| CA11 | Os quatro fornecedores executam como processos separados, em portas diferentes (RNF02). |
