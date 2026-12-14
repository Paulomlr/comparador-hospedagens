# Comparador de Hospedagens - Trabalho 2

Sistemas Distribuídos (UNIFESSPA, FACSI). Aplicação Web que evolui o Trabalho 1: o usuário pesquisa pelo navegador, o backend consulta quatro fornecedores independentes por REST/JSON e continua respondendo quando algum deles falha.

```
Navegador (8000) --> Backend (8080) --> Fornecedores A, B, C e D (6001 a 6004)
```

Contra falhas, o backend usa tempo limite de 3 s, uma nova tentativa, Circuit Breaker (disjuntor) e resultado parcial. Os detalhes estão em [tolerância a falhas](docs/tolerancia_falhas.md).

## Onde está cada coisa

| Pasta | Conteúdo |
|---|---|
| `fornecedores/` | o serviço de fornecedor (o mesmo programa roda quatro vezes) e os dados simulados |
| `backend/` | API, nova tentativa, disjuntor e registro de falhas |
| `frontend/` | página de pesquisa e simulador de falhas |
| `testes/` | teste automático |
| `experimentos/` | script dos 6 experimentos, gráficos e [relatório](experimentos/resultados/relatorio_experimental.md) |
| `docs/` | [requisitos](docs/requisitos.md), [modelagem](docs/modelagem.md), [protocolo e endpoints](docs/api.md), [tolerância a falhas](docs/tolerancia_falhas.md) |
| `docs/apresentacao/` | [slides](docs/apresentacao/apresentacao.pptx) e roteiro das falas ([PDF](docs/apresentacao/roteiro.pdf) ou [texto](docs/apresentacao/roteiro.md)) |

## Instalar

Precisa do Python 3 (testado com o 3.15 no Windows e o 3.9 no macOS). Só é preciso fazer uma vez. Todos os comandos deste arquivo são dentro da pasta `trabalho2`.

Windows:

```powershell
python -m venv .venv
.venv\Scripts\python -m pip install -r requirements.txt
```

macOS ou Linux:

```bash
python3 -m venv .venv
.venv/bin/pip install -r requirements.txt
```

## Executar

O sistema são seis programas: quatro fornecedores, o backend e o servidor do frontend. Depois de ligar, abra http://127.0.0.1:8000. A página precisa ser aberta por esse endereço: abrindo o `index.html` direto do arquivo, a pesquisa não funciona.

Windows:

```powershell
.\iniciar_sistema.bat
```

Ele abre cada programa em uma janela e depois o navegador. Para encerrar, feche as janelas.

macOS ou Linux (cole o bloco inteiro no terminal):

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

Para encerrar, aperte Ctrl+C. No Mac pode aparecer o aviso `NotOpenSSLWarning`, que não impede o funcionamento.

Os números no fim de cada fornecedor são a porta e o atraso normal em segundos.

## Testar

O teste sobe o sistema em portas livres e confere o funcionamento normal e as falhas.

Windows:

```powershell
.venv\Scripts\python testes\teste_sistema.py
```

macOS ou Linux:

```bash
.venv/bin/python testes/teste_sistema.py
```

## Rodar os experimentos

Feche o sistema antes. Leva alguns minutos e **substitui os resultados** usados no relatório e nos slides, que foram medidos no Windows. No macOS os tempos com fornecedor desligado são diferentes, porque a conexão recusada falha na hora.

Windows:

```powershell
.venv\Scripts\python experimentos\experimentos.py
.venv\Scripts\python experimentos\graficos.py
```

macOS ou Linux:

```bash
.venv/bin/python experimentos/experimentos.py
.venv/bin/python experimentos/graficos.py
```

Para só conferir se os experimentos rodam, sem mexer nos resultados, acrescente `--rapido` ao primeiro comando.

## Roteiro da demonstração

Comece com o sistema recém-ligado. O simulador de falhas é aberto pelo link no rodapé da página.

| Passo | O que mostrar | Como fazer | O que aparece |
|---|---|---|---|
| 1 | Consulta normal | pesquisar Rio de Janeiro | 8 hospedagens, cerca de 2 s |
| 2 | Nova tentativa | "Falhar a próxima" no A e pesquisar | A respondeu com 2 tentativas |
| 3 | Latência, resultado parcial e Circuit Breaker | "Lento (10 s)" no D e pesquisar 3 vezes | 6 hospedagens em cerca de 6,5 s; na terceira o disjuntor abre |
| 4 | Chamada bloqueada | pesquisar de novo | D "Bloqueado", cerca de 1,5 s |
| 5 | Recuperação do disjuntor | "Voltar ao normal" no D, esperar 15 s e pesquisar | o teste dá certo, 8 hospedagens |
| 6 | Interrupção de um serviço | parar o processo do C e pesquisar | C indisponível, resultado parcial |
| 7 | Volta do serviço | ligar o C de novo e pesquisar | 8 hospedagens, sem reiniciar o backend |

Para a comunicação entre as partes, mostre a aba Rede do navegador (frontend para backend) e o que os fornecedores e o backend imprimem no terminal.

Para parar o Fornecedor C, feche a janela dele (Windows) ou rode em outro terminal (macOS ou Linux):

```bash
pkill -f 'fornecedor.py C'
```

Para ligar de novo:

```powershell
.venv\Scripts\python fornecedores\fornecedor.py C 6003 1.5
```

```bash
.venv/bin/python fornecedores/fornecedor.py C 6003 1.5
```
