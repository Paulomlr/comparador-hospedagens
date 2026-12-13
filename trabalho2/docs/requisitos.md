# Requisitos - Comparador de Hospedagens (Trabalho 2)

O tema é o mesmo do Trabalho 1. Agora o sistema é uma aplicação Web: o usuário pesquisa pelo navegador, o backend consulta quatro fornecedores por API REST e o sistema continua funcionando quando algum deles falha.

Fica fora do escopo: reserva, pagamento, cadastro de usuários e integração com sistemas reais de hospedagem. Os dados são simulados.

## Atores

| Ator | Descrição |
|---|---|
| Usuário | Pesquisa hospedagens pela interface Web |
| Testador | Provoca e desfaz falhas nos fornecedores pelo simulador (usado nos testes e na apresentação) |
| Fornecedor de hospedagem | Serviço independente (A, B, C e D) consultado pelo backend |

## Requisitos funcionais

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

## Requisitos não funcionais

| Código | Requisito |
|---|---|
| RNF01 | O frontend e o backend devem ser independentes e se comunicar por HTTP. |
| RNF02 | Cada fornecedor deve executar em um processo próprio, com porta própria. |
| RNF03 | A comunicação entre os componentes deve usar REST com JSON. |
| RNF04 | O backend não deve esperar um fornecedor indefinidamente: cada tentativa tem tempo limite de 3 segundos. |
| RNF05 | A falha de um fornecedor não deve interromper a aplicação. |
| RNF06 | Os fornecedores devem ser consultados ao mesmo tempo, para o tempo total ficar próximo do mais lento. |
| RNF07 | O sistema deve permitir repetir os experimentos de desempenho e de falhas por um script. |
