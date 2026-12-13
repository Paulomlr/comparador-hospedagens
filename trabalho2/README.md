# Comparador de Hospedagens - Trabalho 2

Sistemas Distribuídos (UNIFESSPA, FACSI). Aplicação Web que evolui o Trabalho 1: o usuário pesquisa pelo navegador, o backend consulta quatro fornecedores independentes por REST/JSON e continua respondendo quando algum deles falha.

```
Navegador (8000) --> Backend (8080) --> Fornecedores A, B, C e D (6001 a 6004)
```

## Onde está cada coisa

| Pasta | Conteúdo |
|---|---|
| `fornecedores/` | o serviço de fornecedor (o mesmo programa roda quatro vezes) |
| `backend/` | API, nova tentativa, disjuntor e registro de falhas |
| `frontend/` | página de pesquisa e simulador de falhas |
| `testes/` | teste automático |
| `experimentos/` | script dos 6 experimentos, gráficos e [relatório](experimentos/resultados/relatorio_experimental.md) |
| `docs/` | [requisitos](docs/requisitos.md), [modelagem](docs/modelagem.md), [protocolo e endpoints](docs/api.md), [tolerância a falhas](docs/tolerancia_falhas.md) |

## Instalar

Precisa do Python 3 (foi testado com o 3.15 no Windows). Os comandos abaixo são dentro da pasta `trabalho2`.

```powershell
python -m venv .venv
```

```powershell
.venv\Scripts\python -m pip install -r requirements.txt
```

## Executar

```powershell
.\iniciar_sistema.bat
```

Ele abre os quatro fornecedores, o backend e o servidor do frontend, cada um em uma janela, e depois o navegador em http://127.0.0.1:8000. Para encerrar, feche as janelas. A página precisa ser aberta por esse endereço: abrindo o `index.html` direto do arquivo, a pesquisa não funciona.

## Testar

```powershell
.venv\Scripts\python testes\teste_sistema.py
```

## Rodar os experimentos

Feche o sistema antes. Leva alguns minutos e substitui os resultados.

```powershell
.venv\Scripts\python experimentos\experimentos.py
```

```powershell
.venv\Scripts\python experimentos\graficos.py
```

## Roteiro da demonstração

O simulador de falhas é aberto pelo link no rodapé da página. Entre um passo e outro, clique em "Voltar ao normal".

| O que mostrar | Como fazer | O que aparece |
|---|---|---|
| Interface e consulta normal | pesquisar Rio de Janeiro | 8 hospedagens, cerca de 2 s |
| Comunicação entre as partes | olhar as janelas do backend e dos fornecedores | cada pedido é impresso |
| Nova tentativa | "Falhar a próxima" no A e pesquisar | A respondeu com 2 tentativas |
| Latência | "Lento (10 s)" no D e pesquisar | D demorou demais, cerca de 6,5 s, 6 hospedagens |
| Interrupção e resultado parcial | fechar a janela do Fornecedor C e pesquisar | aviso de resultado parcial |
| Circuit Breaker | com o C fechado, pesquisar até 3 vezes | disjuntor aberto e, depois, "Bloqueado" |
| Recuperação | ligar o C de novo, esperar 15 s e pesquisar | teste do disjuntor deu certo, 8 hospedagens |

Para ligar de novo o Fornecedor C:

```powershell
.venv\Scripts\python fornecedores\fornecedor.py C 6003 1.5
```
