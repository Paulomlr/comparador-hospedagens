# Modelagem

## Casos de uso

```mermaid
flowchart LR
    U([Usuário])
    T([Testador])
    F([Fornecedores A, B, C e D])

    subgraph Sistema
        UC1(["Pesquisar hospedagens"])
        UC2(["Ver resultados e fornecedores sem resposta"])
        UC3(["Consultar fornecedores"])
        UC4(["Registrar tempos e falhas"])
        UC5(["Provocar e desfazer falhas"])
    end

    U --> UC1
    U --> UC2
    UC1 -. inclui .-> UC3
    UC1 -. inclui .-> UC4
    UC3 --> F
    T --> UC5
    UC5 --> F
```

## Arquitetura distribuída

```mermaid
flowchart LR
    N["Navegador (frontend)<br>porta 8000"]
    S["Simulador de falhas<br>porta 8000"]
    B["Backend<br>porta 8080"]
    A["Fornecedor A<br>porta 6001"]
    Bf["Fornecedor B<br>porta 6002"]
    C["Fornecedor C<br>porta 6003"]
    D["Fornecedor D<br>porta 6004"]
    L[("registro_falhas.csv")]

    N -- "GET /api/pesquisa" --> B
    B -- "GET /api/hospedagens" --> A
    B --> Bf
    B --> C
    B --> D
    B --> L
    S -. "/admin" .-> A
    S -.-> Bf
    S -.-> C
    S -.-> D
```

Cada caixa com porta é atendida por um processo (o comparador e o simulador são páginas do mesmo servidor de arquivos). O backend não guarda dados das hospedagens: eles ficam em cada fornecedor.

## Sequência: pesquisar hospedagens

```mermaid
sequenceDiagram
    actor U as Usuário
    participant F as Frontend
    participant B as Backend
    participant S as Fornecedor (A, B, C e D)

    U->>F: preenche a pesquisa
    F->>B: GET /api/pesquisa
    B->>B: valida os dados
    par para cada fornecedor, ao mesmo tempo
        alt circuito aberto
            B->>B: não chama o fornecedor
        else circuito fechado ou teste
            B->>S: GET /api/hospedagens
            alt respondeu
                S-->>B: 200 com as hospedagens
            else timeout, erro de conexão ou HTTP 5xx
                B->>B: espera 0,5 s
                B->>S: nova tentativa (não há no teste do disjuntor)
                S-->>B: resposta ou nova falha
            end
            B->>B: atualiza o disjuntor
        end
    end
    B->>B: junta, ordena e registra
    B-->>F: hospedagens e situação de cada fornecedor
    F-->>U: mostra os resultados e os avisos
```

## Circuit Breaker

Existe um disjuntor para cada fornecedor.

```mermaid
stateDiagram-v2
    [*] --> Fechado
    Fechado --> Aberto : 3 pesquisas seguidas com falha
    Aberto --> MeioAberto : pesquisa feita depois de 15 s
    MeioAberto --> Fechado : teste deu certo
    MeioAberto --> Aberto : teste falhou
```

- **Fechado:** as chamadas passam normalmente. Um sucesso zera a contagem de falhas.
- **Aberto:** o fornecedor não é chamado e aparece como "Bloqueado".
- **Meio aberto:** só uma chamada de teste é liberada, sem nova tentativa. Outras pesquisas feitas durante o teste continuam bloqueadas.
