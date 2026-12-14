# Roteiro da apresentação - Trabalho 2

As mesmas falas estão nas notas do orador de [apresentacao.pptx](apresentacao.pptx). São uma sugestão: cada um adapta com as próprias palavras. O enunciado não fixa o tempo; a soma abaixo dá cerca de 20 minutos.

| Quem | Slides | Assunto | Tempo |
|---|---|---|---|
| Caius | 1 a 4 | Abertura, problema, requisitos e casos de uso | 3 min 30 s |
| Logan | 5 a 7 | Arquitetura, REST/JSON e sequência | 3 min 30 s |
| Artur | 8 a 10 | Timeout, nova tentativa, Circuit Breaker e registro | 3 min 30 s |
| Paulo | 11 | Demonstração prática | 5 min |
| Felipe | 12 a 15 | Experimentos e conclusões | 4 min 30 s |

## Slide 1: Capa (Caius, 30 s)

Boa tarde. Nosso trabalho é o Comparador de Hospedagens, Tema 4, na segunda etapa: a aplicação Web distribuída com tolerância a falhas. Vamos mostrar os requisitos e a modelagem, a arquitetura, os mecanismos contra falhas, uma demonstração ao vivo e os resultados dos experimentos.

## Slide 2: Do terminal para a Web, tolerando falhas (Caius, 1 min)

No Trabalho 1, o usuário pesquisava pelo terminal e um agregador consultava quatro fornecedores por sockets TCP. Funcionava, mas em um sistema distribuído um fornecedor pode demorar, cair ou falhar por um instante, e isso não pode derrubar a pesquisa inteira. O objetivo agora foi levar o comparador para o navegador, trocar o protocolo próprio por uma API REST com JSON e tratar essas falhas.

## Slide 3: Requisitos (Caius, 1 min)

Atualizamos o documento de requisitos do Trabalho 1. São 11 requisitos funcionais e 7 não funcionais, acima do mínimo de 10 e 6, além de 11 critérios de aceitação. Os principais: consultar quatro fornecedores por REST, ordenar pelo preço, identificar quem não respondeu, mostrar resultado parcial, repetir a chamada em falha temporária e bloquear um fornecedor que falha repetidamente.

## Slide 4: Casos de uso (Caius, 1 min)

Temos três atores: o Usuário, que pesquisa e vê os resultados; o Testador, que provoca falhas pelo simulador; e o Fornecedor, consultado pelo backend. Pesquisar sempre inclui consultar os fornecedores, mostrar o resultado e registrar tempos e falhas. O tratamento de falha estende a consulta, porque só acontece quando um fornecedor falha. Agora o Logan explica a arquitetura.

## Slide 5: Arquitetura distribuída (Logan, 1 min 15 s)

São três camadas. O frontend é HTML, CSS e JavaScript, servido na porta 8000. Ele fala somente com o backend, em Flask, na porta 8080. O backend consulta quatro fornecedores, cada um em um processo próprio, nas portas 6001 a 6004; é o mesmo programa rodando quatro vezes com dados diferentes. O backend não guarda hospedagens, elas ficam nos fornecedores. A página do simulador chama os fornecedores direto, só para provocar falhas nos testes.

## Slide 6: Comunicação REST com JSON (Logan, 1 min)

O enunciado dava duas opções, REST ou SOAP, e escolhemos REST com JSON. O navegador já fala HTTP e JSON, e o Flask com a biblioteca requests resolve os dois lados com pouco código. O frontend chama GET /api/pesquisa no backend; o backend chama GET /api/hospedagens em cada fornecedor. A resposta do backend traz as hospedagens e também a situação de cada fornecedor, e é isso que permite a tela avisar quem não respondeu.

## Slide 7: Sequência de uma pesquisa (Logan, 1 min 15 s)

O usuário preenche o formulário e o frontend chama o backend. O backend valida os dados e, para cada fornecedor, pergunta ao disjuntor se pode chamar. As quatro consultas saem ao mesmo tempo, uma thread por fornecedor, por isso o tempo total fica próximo do mais lento e não da soma. Se der timeout, erro de conexão ou erro 5xx, há uma nova tentativa depois de meio segundo. No fim o backend junta, ordena pelo preço, registra e responde. Agora o Artur explica os mecanismos contra falhas.

## Slide 8: Timeout e nova tentativa (Artur, 1 min)

Cada tentativa espera no máximo 3 segundos. O fornecedor mais lento em funcionamento normal leva 2, então há 1 segundo de folga. Quando a falha pode ser passageira, o backend tenta mais uma vez depois de 0,5 segundo. São no máximo duas tentativas, então não há repetição infinita, e o pior caso fica em torno de 6,5 segundos. Pedido recusado ou resposta fora do formato não são repetidos, porque o resultado seria o mesmo.

## Slide 9: Circuit Breaker, o disjuntor (Artur, 1 min 30 s)

Cada fornecedor tem um disjuntor. Fechado é o normal. Depois de três pesquisas seguidas com falha ele abre, e o backend nem chama o fornecedor: a resposta sai sem esperar por ele. Passados 15 segundos, a próxima pesquisa faz uma única chamada de teste. Se der certo, o circuito fecha; se falhar, abre de novo. Enquanto está aberto ou em teste, o resultado atrasado de uma pesquisa antiga é ignorado. A imagem de baixo é a tela real com o fornecedor D bloqueado.

## Slide 10: Resultado parcial e registro de falhas (Artur, 1 min)

Quando um fornecedor falha, os outros três continuam. O usuário recebe o que chegou, com um aviso dizendo quem não respondeu. Além disso, o backend grava uma linha por fornecedor a cada pesquisa: horário, serviço, tempo de resposta, tentativas, se houve timeout, o erro, o estado do circuito e a disponibilidade. Foi desse registro que saiu a análise dos experimentos. Agora o Paulo faz a demonstração.

## Slide 11: Demonstração (Paulo, 5 min)

ANTES DE COMEÇAR: sistema recém-ligado, comparador aberto em uma aba, simulador em outra (link no rodapé), janelas do backend e fornecedores visíveis. Aperte F12 (no Mac, Cmd+Option+I), aba Rede, para mostrar a chamada do frontend ao backend; as linhas impressas no terminal mostram a chamada do backend aos fornecedores.


1) Pesquisar Rio de Janeiro: 8 hospedagens em cerca de 2 s.

2) Simulador, A, 'Falhar a próxima'; pesquisar: A responde com 2 tentativas.

3) Simulador, D, 'Lento (10 s)'; pesquisar 3 vezes: cerca de 6,5 s cada, 6 hospedagens; na terceira o disjuntor abre.

4) Pesquisar mais uma vez: D aparece como Bloqueado e o tempo cai para cerca de 1,5 s.

5) Simulador, D, 'Voltar ao normal'; esperar 15 s; pesquisar: o teste dá certo, 8 hospedagens.

6) Parar o processo do C (Mac: pkill -f 'fornecedor.py C'; Windows: fechar a janela); pesquisar: indisponível, resultado parcial.

7) Religar o C (Mac: .venv/bin/python fornecedores/fornecedor.py C 6003 1.5; Windows: .venv\Scripts\python fornecedores\fornecedor.py C 6003 1.5); pesquisar: volta sem reiniciar o backend.

Se algo falhar ao vivo, use as telas dos slides 9 e 10.

## Slide 12: Funcionamento normal e latência (Felipe, 1 min 15 s)

Com tudo ligado, a média de 10 pesquisas foi de 2,02 segundos, o tempo do fornecedor mais lento; a soma dos quatro seria cerca de 5,04. No experimento de latência, abaixo do timeout o tempo total acompanha o mais lento. Com 4 segundos de atraso passa do limite: são duas tentativas de 3 segundos, a resposta sai em 6,5 e os dados do fornecedor lento são perdidos. Também testamos 8 segundos no D, com o mesmo resultado. Estas medições foram feitas no Windows.

## Slide 13: Falhas, disjuntor e recuperação (Felipe, 1 min 30 s)

Aqui desligamos o fornecedor C. Enquanto o circuito estava fechado, cada pesquisa levava 4,6 segundos, porque no Windows uma conexão recusada demora cerca de 2 segundos e há duas tentativas. Na terceira falha o disjuntor abriu e o tempo voltou a 2 segundos. As barras roxas são os testes: o primeiro falhou, o segundo, com o C religado, fechou o circuito. No Mac a conexão recusada falha na hora, então lá essa diferença de tempo não aparece. Derrubando o C no meio de uma consulta, a resposta saiu parcial em 3 segundos. E religando um fornecedor, ele voltou sem reiniciar o backend nas 5 repetições.

## Slide 14: Várias pesquisas ao mesmo tempo (Felipe, 45 s)

Disparamos de 1 a 50 pesquisas simultâneas, três vezes cada. Todas as 258 receberam as 8 hospedagens, e o tempo médio subiu pouco, de 2,06 para 2,27 segundos. Não testamos acima de 50, então não sabemos onde o sistema começaria a piorar.

## Slide 15: Conclusões (Felipe, 1 min)

Concluindo: o timeout impede que um serviço lento prenda a resposta; a nova tentativa resolve falha passageira, mas só aumenta a espera contra um serviço que continua fora; o disjuntor evita essa espera, em troca de demorar até 15 segundos para perceber que o serviço voltou. O usuário sempre recebeu o que estava disponível. E o limite do nosso sistema: tolerar falha de fornecedor não torna tudo tolerante, porque o backend é um só.

## Slide 16: Obrigado (Todos, perguntas)

Obrigado. Ficamos à disposição para perguntas.

## Como ligar o sistema antes da apresentação

No Windows: `.\iniciar_sistema.bat`, dentro da pasta `trabalho2`.

No Mac, na pasta `trabalho2` (a instalação está no README; use `.venv/bin/python` no lugar de `.venv\Scripts\python`):

```bash
bash <<'EOF'
trap 'kill 0' INT
.venv/bin/python fornecedores/fornecedor.py A 6001 0.5 &
.venv/bin/python fornecedores/fornecedor.py B 6002 1 &
.venv/bin/python fornecedores/fornecedor.py C 6003 1.5 &
.venv/bin/python fornecedores/fornecedor.py D 6004 2 &
.venv/bin/python backend/app.py &
.venv/bin/python -m http.server 8000 --bind 127.0.0.1 --directory frontend &
wait
EOF
```

Depois abra http://127.0.0.1:8000.

## Perguntas que o professor pode fazer

Todos devem saber responder.

| Pergunta | Resposta curta |
|---|---|
| Por que REST e não SOAP? | O enunciado pede uma das duas. O navegador já fala HTTP e JSON, e Flask com `requests` resolve com pouco código. |
| Ainda há sockets TCP? | Sim, por baixo: HTTP roda sobre TCP. Agora usamos um protocolo padrão em vez do nosso. |
| Por que timeout de 3 s? | O fornecedor normal mais lento leva 2 s; há 1 s de folga. |
| Por que só 2 tentativas? | Mais tentativas multiplicariam a espera contra um serviço fora do ar. |
| Onde está a concorrência? | O backend cria uma thread por fornecedor (`ThreadPoolExecutor`). |
| O número de hóspedes muda o preço? | Não. Ele é validado e enviado, mas os preços simulados não variam com ele. |
| E se o backend cair? | A aplicação para: é um ponto único de falha, registrado nas limitações. |
| Os tempos no Mac são iguais aos do relatório? | Não em tudo: o relatório foi medido no Windows. No Mac a conexão recusada falha na hora. |
