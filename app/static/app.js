"use strict";

const byId = id => document.getElementById(id);
const input = byId("input");
const mode = byId("mode");
const submit = byId("submit");
let fields = [];
let revision = 0;

function show(state, title, description) {
  document.querySelector("aside").dataset.state = state;
  byId("result").textContent = title;
  byId("description").textContent = description;
}

function resetResult() {
  revision++;
  show("", "Aguardando análise", "A previsão do modelo aparecerá aqui.");
}

function fill(text) {
  input.value = text;
  resetResult();
  input.focus();
}

function extract(text) {
  const words = text.toLowerCase().match(/[a-z0-9]+/g) || [];
  const chars = Array.from(text);
  const runs = (text.match(/[A-Z]+/g) || []).map(run => run.length);
  const total = runs.reduce((sum, size) => sum + size, 0);
  const counts = new Map();
  for (const word of words) counts.set(word, (counts.get(word) || 0) + 1);

  const frequencies = fields.slice(0, 54).map(name => {
    if (name.startsWith("word_freq_")) {
      return 100 * (counts.get(name.slice(10)) || 0) / (words.length || 1);
    }
    return 100 * chars.filter(char => char === name.slice(10)).length / chars.length;
  });
  return [...frequencies, total / (runs.length || 1), Math.max(0, ...runs), total];
}

function parseCsv(text) {
  const cells = text.trim().split(",").map(value => value.trim());
  if (cells.length !== 57 || cells.some(value => !value || !Number.isFinite(Number(value)))) {
    throw new Error("Use 57 números separados por vírgulas, com ponto decimal e sem a classe.");
  }
  return cells.map(Number);
}

mode.onchange = () => {
  const csv = mode.value === "csv";
  byId("examples").hidden = csv;
  input.placeholder = csv ? "57 valores na ordem da UCI, sem o rótulo. Exemplo: 0,0.64,0.64,…" : "Cole aqui o conteúdo do e-mail…";
  fill("");
};
input.oninput = resetResult;
byId("clear").onclick = () => fill("");
byId("work").onclick = () => fill("Hi George, the project meeting is scheduled for Monday at the lab. Please bring the data and the original report. See you there.");
byId("offer").onclick = () => fill("Congratulations! You have been selected to receive a free gift worth $500. This special offer is available for a limited time only. Claim your prize today and save money on every purchase! Click the link below to confirm your email address and get your bonus at no extra cost. To remove your address from our mailing list, reply with the word REMOVE.");
byId("job").onclick = () => fill("Remote job opportunity! Earn up to $500/day working 2 hours from home. No experience needed. Reply YES to start.");

document.querySelector("form").onsubmit = async event => {
  event.preventDefault();
  const current = ++revision;
  submit.disabled = true;
  try {
    if (!input.value.trim()) throw new Error("Digite uma mensagem ou selecione um exemplo.");
    const values = mode.value === "csv" ? parseCsv(input.value) : extract(input.value);
    const atributos = Object.fromEntries(fields.map((name, i) => [name, values[i]]));
    show("", "Analisando…", "Consultando o modelo.");
    const response = await fetch("/api/predicao", {
      method: "POST", headers: {"Content-Type": "application/json"},
      body: JSON.stringify({atributos})
    });
    const data = await response.json();
    if (!response.ok) throw new Error(data.detail);
    if (current !== revision) return;
    if (data.classe === 1) show("spam", "Provável spam", "Classe 1 · Revise a mensagem antes de abrir links ou anexos.");
    else show("ok", "Provável e-mail legítimo", "Classe 0 · A previsão não garante a segurança da mensagem.");
    document.querySelector("aside").scrollIntoView({block: "nearest"});
  } catch (error) {
    if (current === revision) show("error", "Falha na análise", error instanceof TypeError ? "Verifique a conexão com a API." : error.message);
  } finally {
    submit.disabled = false;
  }
};

async function init() {
  try {
    const response = await fetch("/api/campos");
    if (!response.ok) throw new Error();
    fields = await response.json();
    submit.disabled = false;
  } catch {
    show("error", "API indisponível", "Recarregue a página para tentar novamente.");
  }
}
init();
