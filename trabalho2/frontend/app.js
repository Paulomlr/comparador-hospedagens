// Envia a pesquisa ao backend e mostra o que voltou.

const BACKEND = "http://127.0.0.1:8080";

// situação devolvida pelo backend -> [texto, cor]
const SITUACOES = {
  sucesso: ["Respondeu", "bom"],
  timeout: ["Demorou demais", "ruim"],
  indisponivel: ["Indisponível", "ruim"],
  erro: ["Erro na resposta", "ruim"],
  recusado: ["Recusou o pedido", "ruim"],
  circuito_aberto: ["Bloqueado", "atencao"],
};

// desenhos fixos para cada tipo de hospedagem (traços de um SVG 24x24)
const ICONES = {
  hotel: "M4 21V5l8-2 8 2v16M2 21h20M9 8h1M14 8h1M9 12h1M14 12h1M10 21v-4h4v4",
  pousada: "M3 11l9-7 9 7M5 10v11h14V10M10 21v-6h4v6",
  hostel: "M4 3v18M20 3v18M4 9h16M4 17h16M7 9V6h5v3M7 17v-3h5v3",
  resort: "M12 21c0-5 1-9 2-11M14 10c-2-4-7-3-9 0 3-1 6-1 9 0M14 10c1-4 5-5 7-2-3 0-5 0-7 2M14 10c3-1 5 1 5 5-1-3-3-4-5-5M4 21h16",
  apartamento: "M6 21V3h12v18M3 21h18M9 7h2M13 7h2M9 11h2M13 11h2M9 15h2M13 15h2",
};

const elemento = (id) => document.getElementById(id);
const formulario = elemento("formulario");
const reais = new Intl.NumberFormat("pt-BR", { style: "currency", currency: "BRL" });
const segundos = (ms) => (ms / 1000).toLocaleString("pt-BR", { maximumFractionDigits: 2 }) + " s";
const plural = (n, palavra) => `${n} ${palavra}${n === 1 ? "" : "s"}`;

// "2026-12-10" (campo de data) -> "10/12/2026" (formato da API)
const paraFormatoApi = (data) => data.split("-").reverse().join("/");

// data de hoje + n dias, no formato do campo de data (horário local)
function daquiA(dias) {
  const data = new Date();
  data.setDate(data.getDate() + dias);
  data.setMinutes(data.getMinutes() - data.getTimezoneOffset());
  return data.toISOString().slice(0, 10);
}

// usa textContent, então o que vem do servidor nunca é interpretado como HTML
function criar(marca, classe, texto) {
  const novo = document.createElement(marca);
  if (classe) novo.className = classe;
  if (texto !== undefined) novo.textContent = texto;
  return novo;
}

function icone(tipo) {
  const caixa = criar("div", "icone");
  // o conteúdo vem só da tabela ICONES acima, nunca do servidor
  caixa.innerHTML = `<svg viewBox="0 0 24 24" aria-hidden="true"><path d="${ICONES[tipo] || ICONES.hotel}"/></svg>`;
  return caixa;
}

function itemHospedagem(h, maisBarata, noites) {
  const item = criar("li", `hospedagem ${h.tipo}` + (maisBarata ? " mais-barata" : ""));

  const dados = criar("div");
  if (maisBarata) dados.append(criar("span", "etiqueta", "Menor preço"));
  dados.append(criar("h3", "", h.nome));

  const detalhes = criar("div");
  const estrelas = criar("span", "estrelas", "★".repeat(h.estrelas));
  estrelas.title = plural(h.estrelas, "estrela");
  detalhes.append(criar("span", "tipo", h.tipo), estrelas);
  dados.append(detalhes, criar("div", "fonte", `Oferta do ${h.fonte}`));

  const preco = criar("div", "preco");
  preco.append(
    criar("strong", "", reais.format(h.preco_total)),
    criar("span", "", `${plural(noites, "diária")} de ${reais.format(h.preco_diaria)}`),
  );

  item.append(icone(h.tipo), dados, preco);
  return item;
}

function textoDisjuntor(f) {
  if (f.teste_disjuntor) {
    return f.circuito === "fechado"
      ? "Teste do disjuntor deu certo, fechado de novo"
      : "Teste do disjuntor falhou, aberto de novo";
  }
  if (f.circuito === "fechado") return "Disjuntor fechado";
  if (f.circuito === "meio_aberto") return "Disjuntor meio aberto";
  return `Disjuntor aberto, testa em ${Math.ceil(f.segundos_para_testar)} s`;
}

function itemFornecedor(f) {
  const [texto, cor] = SITUACOES[f.status] || [f.status, "ruim"];
  const item = criar("div", `fornecedor ${cor}`);
  item.append(
    criar("strong", "", f.fonte),
    criar("div", "situacao", texto),
    criar("div", "", `${segundos(f.tempo_ms)}, ${plural(f.tentativas, "tentativa")}`),
    criar("div", "", textoDisjuntor(f)),
  );
  return item;
}

function mostrarAviso(texto, erro = false) {
  const aviso = elemento("aviso");
  aviso.textContent = texto;
  aviso.className = erro ? "erro" : "";
  aviso.hidden = !texto;
}

function mostrarResultado(dados, destino, noites) {
  elemento("lista").replaceChildren(
    ...dados.hospedagens.map((h, i) => itemHospedagem(h, i === 0, noites)));
  elemento("fornecedores").replaceChildren(...dados.fornecedores.map(itemFornecedor));
  elemento("titulo").textContent = `Hospedagens em ${destino}`;
  elemento("tempo").textContent =
    `${dados.hospedagens.length} encontradas para ${plural(noites, "noite")}, ` +
    `consulta feita em ${segundos(dados.tempo_total_ms)}`;
  elemento("destinos").hidden = true;
  elemento("resultados").hidden = false;

  const fora = dados.fornecedores.filter((f) => f.status !== "sucesso").map((f) => f.fonte);
  if (dados.status === "erro") {
    mostrarAviso("Nenhum fornecedor respondeu. Tente novamente em instantes.", true);
  } else if (dados.parcial) {
    mostrarAviso(`Resultado parcial: sem resposta de ${fora.join(", ")}.`);
  } else if (!dados.hospedagens.length) {
    mostrarAviso("Nenhuma hospedagem encontrada para esse destino.");
  } else {
    mostrarAviso("");
  }
}

async function pesquisar(evento) {
  evento.preventDefault();
  const campos = new FormData(formulario);
  const parametros = new URLSearchParams({
    destino: campos.get("destino"),
    checkin: paraFormatoApi(campos.get("checkin")),
    checkout: paraFormatoApi(campos.get("checkout")),
    hospedes: campos.get("hospedes"),
  });
  const noites = Math.round(
    (new Date(campos.get("checkout")) - new Date(campos.get("checkin"))) / 86400000);

  const botao = elemento("botao");
  botao.disabled = true;
  elemento("consultando").hidden = false;
  mostrarAviso("");
  try {
    const resposta = await fetch(`${BACKEND}/api/pesquisa?${parametros}`);
    const dados = await resposta.json();
    if (resposta.ok) {
      mostrarResultado(dados, campos.get("destino"), noites);
    } else {
      elemento("resultados").hidden = true;
      mostrarAviso(dados.mensagem, true);
    }
  } catch {
    elemento("resultados").hidden = true;
    mostrarAviso("Não foi possível falar com o backend. Ele está ligado?", true);
  } finally {
    botao.disabled = false;
    elemento("consultando").hidden = true;
  }
}

formulario.addEventListener("submit", pesquisar);

// datas já preenchidas: daqui a uma semana, por três noites
formulario.checkin.min = daquiA(0);
formulario.checkout.min = daquiA(1);
formulario.checkin.value = daquiA(7);
formulario.checkout.value = daquiA(10);

for (const botao of document.querySelectorAll("[data-destino]")) {
  botao.addEventListener("click", () => {
    if (elemento("botao").disabled) return; // já há uma pesquisa em andamento
    formulario.destino.value = botao.dataset.destino;
    formulario.requestSubmit();
  });
}
