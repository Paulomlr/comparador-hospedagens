# Protocolo e endpoints

Foi escolhida a alternativa A: **API REST com JSON** sobre HTTP. O motivo é que o navegador já fala HTTP e JSON, e o Flask e a biblioteca `requests` fazem as duas pontas com pouco código. Datas no formato `DD/MM/AAAA` e valores com ponto decimal.

## Backend (porta 8080)

### GET /api/pesquisa

Parâmetros: `destino`, `checkin`, `checkout`, `hospedes`.

```
GET http://127.0.0.1:8080/api/pesquisa?destino=Rio%20de%20Janeiro&checkin=20/12/2026&checkout=25/12/2026&hospedes=2
```

Resposta (200), resumida:

```json
{
  "status": "sucesso",
  "parcial": true,
  "tempo_total_ms": 3031,
  "hospedagens": [
    {"nome": "Hotel Sol", "tipo": "hotel", "estrelas": 3,
     "preco_diaria": 220.0, "preco_total": 1100.0, "fonte": "Fornecedor B"}
  ],
  "fornecedores": [
    {"fonte": "Fornecedor C", "status": "indisponivel", "mensagem": "não foi possível conectar",
     "tempo_ms": 3010, "tentativas": 2, "circuito": "fechado",
     "segundos_para_testar": 0.0, "teste_disjuntor": false}
  ]
}
```

- `status`: `sucesso` se pelo menos um fornecedor respondeu, `erro` se nenhum respondeu (a resposta continua sendo 200, com a lista vazia).
- `parcial`: `true` quando só uma parte dos fornecedores respondeu.
- `fornecedores[].status`: `sucesso`, `timeout`, `indisponivel`, `erro` (resposta fora do formato), `recusado` (o fornecedor não aceitou o pedido) ou `circuito_aberto`.
- `fornecedores[].circuito`: `fechado`, `aberto` ou `meio_aberto`.

Pesquisa inválida (400):

```json
{"status": "erro", "mensagem": "checkout deve ser depois do checkin"}
```

## Fornecedores (portas 6001 a 6004)

### GET /api/hospedagens

Mesmos parâmetros da pesquisa.

Sucesso (200). O preço total é a diária vezes o número de noites:

```json
{"servico": "Fornecedor A", "status": "sucesso", "hospedagens": [
  {"nome": "Pousada Mar", "tipo": "pousada", "estrelas": 3, "preco_diaria": 250.0, "preco_total": 1250.0}
]}
```

Erro: 400 (dados inválidos) ou 503 (indisponível ou falha simulada).

```json
{"servico": "Fornecedor A", "status": "erro", "mensagem": "serviço indisponível"}
```

### Simulação de falhas

| Endpoint | O que faz |
|---|---|
| `GET /admin/estado` | Mostra a condição atual |
| `POST /admin/estado` | Muda `atraso` (0 a 60 s), `indisponivel` (true ou false) ou `falhas_proximas` (quantos pedidos vão falhar) |
| `POST /admin/normal` | Volta à condição inicial |

```json
{"atraso": 8}
```

Resposta:

```json
{"servico": "Fornecedor A", "atraso": 8.0, "indisponivel": false, "falhas_proximas": 0}
```

Esses endpoints não pedem senha. Eles existem só para os testes e os serviços atendem apenas na própria máquina.
