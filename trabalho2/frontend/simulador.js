// Ferramenta de teste: chama os endpoints /admin de cada fornecedor.

const FORNECEDORES = [
  ["Fornecedor A", "http://127.0.0.1:6001"],
  ["Fornecedor B", "http://127.0.0.1:6002"],
  ["Fornecedor C", "http://127.0.0.1:6003"],
  ["Fornecedor D", "http://127.0.0.1:6004"],
];

const ACOES = [
  ["Lento (10 s)", "/admin/estado", { atraso: 10 }],
  ["Indisponível", "/admin/estado", { indisponivel: true }],
  ["Falhar a próxima", "/admin/estado", { falhas_proximas: 1 }],
  ["Voltar ao normal", "/admin/normal", {}, "normal"],
];

function criarPainel([nome, endereco]) {
  const painel = document.createElement("section");
  painel.className = "painel";
  const titulo = document.createElement("h3");
  titulo.textContent = nome;
  const condicao = document.createElement("p");
  painel.append(titulo, condicao);

  async function chamar(caminho, corpo) {
    try {
      const opcoes = corpo
        ? { method: "POST", headers: { "Content-Type": "application/json" }, body: JSON.stringify(corpo) }
        : {};
      const estado = await (await fetch(endereco + caminho, opcoes)).json();
      condicao.textContent =
        `${estado.indisponivel ? "Indisponível" : "Ligado"}, atraso de ${estado.atraso} s` +
        (estado.falhas_proximas ? ", vai falhar a próxima" : "");
    } catch {
      condicao.textContent = "Desligado (processo parado)";
    }
  }

  for (const [texto, caminho, corpo, classe] of ACOES) {
    const botao = document.createElement("button");
    botao.textContent = texto;
    if (classe) botao.className = classe;
    botao.addEventListener("click", () => chamar(caminho, corpo));
    painel.append(botao);
  }

  chamar("/admin/estado");
  setInterval(() => chamar("/admin/estado"), 2000);
  return painel;
}

document.getElementById("paineis").append(...FORNECEDORES.map(criarPainel));
