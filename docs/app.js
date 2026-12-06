"use strict";

const data = globalThis.portfolio;
const byId = (id) => document.getElementById(id);
const dictionary = (rows) => Object.fromEntries(rows.map((row) => [row.id, row]));
const sources = dictionary(data.sources);
const models = dictionary(data.equipment);
const cases = dictionary(data.cases);
const labels = data.labels;
const gates = {pending:"Validación pendiente", eligible:"Elegible", ineligible:"No elegible"};
const money = (amount, currency = "PEN") =>
  new Intl.NumberFormat("es-PE", {style:"currency", currency, maximumFractionDigits:2}).format(amount);
const escape = (value) => String(value ?? "").replace(/[&<>"']/g, (c) => ({
  "&":"&amp;", "<":"&lt;", ">":"&gt;", '"':"&quot;", "'":"&#39;"
})[c]);

function cite(id, page) {
  const source = sources[id];
  const url = new URL(source.url);
  if (page) url.hash = "page=" + page;
  return '<a href="' + escape(url.href) + '" target="_blank" rel="noopener">' +
    escape(source.title + (page ? " · p. " + page : "")) + " ↗</a>";
}

function options(id, entries) {
  byId(id).replaceChildren(...entries.map(([value, label]) => new Option(label, value)));
}
const format = (value, unit) => {
  if (value === null) return "";
  const displayed = Array.isArray(value) ? value.join("–") :
    typeof value === "boolean" ? (value ? "Sí" : "No") : value;
  return String(displayed) + (unit ? " " + unit : "");
};
const operators = {gte:"≥ ", lte:"≤ ", eq:"", covers:"Cubre ", within:"Dentro de ", manual:""};
const pageSize = 12;
let currentPage = 0;

function selection() {
  const currentCase = byId("case").value;
  const model = byId("model").value;
  const status = byId("status").value;
  const search = byId("search").value.toLocaleLowerCase().trim();
  return data.matrix.filter((row) => row.case_id === currentCase &&
    (!model || row.equipment_id === model) && (!status || row.status === status) &&
    (row.id + " " + row.label).toLocaleLowerCase().includes(search));
}

function renderMatrix() {
  const rows = selection();
  const offset = currentPage * pageSize;
  const visible = rows.slice(offset, offset + pageSize);
  byId("count").textContent = rows.length + " evaluaciones" +
    (rows.length ? " · mostrando " + (offset + 1) + "–" + (offset + visible.length) : "");
  byId("prev").disabled = currentPage === 0;
  byId("next").disabled = offset + visible.length >= rows.length;
  byId("matrix").innerHTML = visible.map((row) => {
    const target = operators[row.op] + format(row.target, row.unit);
    const details = row.facts.map((fact) =>
      "<li>" + escape(format(fact.value, fact.unit)) + " " + escape(fact.note) +
      "<br>" + cite(fact.source, fact.page) + "</li>").join("");
    return "<tr><td><strong>" + escape(row.id + " · " + row.label) + "</strong><small>" +
      escape([row.mandatory ? "Obligatorio" : "Deseable", target].filter(Boolean).join(" · ")) +
      "</small></td><td>" + escape(models[row.equipment_id].name) + '</td><td><span class="pill ' +
      row.status + '">' + escape(labels[row.status]) + "</span></td><td><details><summary>Ver evidencia</summary><p>" +
      escape(row.reason) + "</p><p>" + cite(row.source, row.page) + "</p>" +
      (details ? "<ul>" + details + "</ul>" : "") + "</details></td></tr>";
  }).join("") || '<tr><td colspan="4">Sin evaluaciones para estos filtros.</td></tr>';
  byId("summary").innerHTML = data.summary.filter((row) => row.case_id === byId("case").value &&
    (!byId("model").value || row.equipment_id === byId("model").value)).map((row) => {
    const count = Object.keys(labels).reduce((total, key) => total + row[key], 0);
    const bar = Object.keys(labels).map((status) => '<span class="' + status + '" style="width:' +
      (row[status] / count * 100) + '%"></span>').join("");
    return '<article class="panel"><h3>' + escape(models[row.equipment_id].name) + "</h3><p>" +
      gates[row.gate] + '</p><div class="bar" aria-hidden="true">' + bar + "</div><p>" +
      Object.keys(labels).map((status) => row[status] + " " + labels[status].toLowerCase()).join(" · ") +
      "</p></article>";
  }).join("");
  byId("sensitivity").innerHTML = "<p>" + escape(cases[byId("case").value].name) +
    " · No hay alternativas elegibles con TCO y criterios deseables verificados para puntuar.</p>" +
    '<table><thead><tr><th>Peso técnico</th><th>Peso económico</th><th>Posición</th></tr></thead><tbody>' +
    data.sensitivity.map(({quality_weight: w}) =>
      "<tr><td>" + (100 * w) + " %</td><td>" + (100 * (1 - w)) + " %</td><td>Sin clasificación</td></tr>").join("") +
    "</tbody></table>";
}

function renderPurchases() {
  const category = byId("category").value;
  const rows = data.purchases.filter((row) => !category || row.category === category);
  byId("purchases").innerHTML = rows.toSorted((a,b) => b.date.localeCompare(a.date)).map((row) =>
    "<tr><td><strong>" + escape(row.date) + "</strong><small>" + escape(row.buyer) +
    "</small></td><td>" + escape(row.description) + "<small>" + escape(row.supplier ?? "Proveedor sin verificar") +
    "</small></td><td><strong>" + money(row.amount, row.currency) + "</strong><small>" +
    escape(row.basis + " · " + row.scope) + "</small></td><td>" + cite(row.source, row.page) + "</td></tr>").join("");
  byId("market-note").textContent = rows.length +
    " observaciones seleccionadas. El conjunto carece de pares con categoría, alcance, base monetaria y cantidad equivalentes para comparar precios unitarios.";
}

const categories = [
  ["equipment","Adquisición",false], ["installation","Instalación",false],
  ["training","Capacitación",false], ["maintenance","Mantenimiento anual",true],
  ["supplies","Consumibles anuales",true], ["operations","Operación anual",true]
];
const bases = ["Hipótesis", "Estimación", "Documentado"];
byId("inputs").innerHTML = categories.map(([id, name]) =>
  "<tr><td>" + name + "</td>" + ["a","b"].map((key) => '<td class="cost"><div class="entries">' +
    '<input type="number" min="0" step="0.01" inputmode="decimal" placeholder="PEN" id="' + key + "-" + id +
    '" aria-label="' + name + ", escenario " + key.toUpperCase() + '">' +
    '<select aria-label="Base del costo de ' + name + ", escenario " + key.toUpperCase() + '">' +
    bases.map((base) => "<option>" + base + "</option>").join("") + "</select></div></td>").join("") + "</tr>").join("");

function numeric(element) {
  return element.validity.valid && element.value !== "" && Number.isFinite(element.valueAsNumber)
    ? element.valueAsNumber : null;
}

function renderCost() {
  const years = numeric(byId("years"));
  const rate = numeric(byId("rate"));
  const budget = numeric(byId("budget"));
  if (years === null || rate === null) {
    byId("results").textContent = "Ingrese un horizonte y una tasa válidos.";
    return;
  }
  let factor = 0;
  for (let y = 1; y <= years; y++) factor += (1 + rate / 100) ** -y;
  byId("results").innerHTML = ["a","b"].map((key) => {
    const amounts = categories.map(([id, , annual]) => {
      const field = byId(key + "-" + id);
      const value = numeric(field);
      return {value: value === null ? null : value * (annual ? factor : 1), basis: field.nextElementSibling.value};
    });
    const valid = amounts.filter((item) => item.value !== null);
    const subtotal = valid.reduce((sum, item) => sum + item.value, 0);
    const complete = valid.length === categories.length;
    const usedBases = [...new Set(valid.map((item) => item.basis))].join(", ");
    return '<article class="panel"><h3>Escenario ' + key.toUpperCase() +
      '</h3><p class="result">' + (complete ? money(subtotal) : "TCO pendiente") + "</p><p>" +
      (complete ? (budget === null ? "Presupuesto sin ingresar" :
        "Presupuesto menos TCO " + money(budget - subtotal)) :
        (categories.length - valid.length) + " rubros pendientes · subtotal " + money(subtotal)) +
      "</p>" + (usedBases ? "<p>Base declarada · " + escape(usedBases) + "</p>" : "") + "</article>";
  }).join("");
}

options("case", data.cases.map(({id,name}) => [id,name]));
options("model", [["","Todos los equipos"], ...data.equipment.map(({id,name}) => [id,name])]);
options("status", [["","Todos los estados"], ...Object.entries(labels)]);
options("category", [["","Todas"], ...[...new Set(data.purchases.map((row) => row.category))].map((name) => [name,name])]);
for (const id of ["case","model","status","search"]) byId(id).addEventListener("input", () => {
  currentPage = 0;
  renderMatrix();
});
for (const [id, step] of [["prev", -1], ["next", 1]]) byId(id).addEventListener("click", () => {
  currentPage += step;
  renderMatrix();
});
byId("category").addEventListener("change", renderPurchases);
byId("costForm").addEventListener("input", renderCost);
byId("costForm").addEventListener("submit", (event) => event.preventDefault());
byId("print").addEventListener("click", () => window.print());
byId("csv").addEventListener("click", () => {
  const entries = [["Caso","Requisito","Etiqueta","Equipo","Estado","Fuente requisito","Página","Evidencias"]];
  for (const row of selection()) {
    entries.push([cases[row.case_id].name, row.id, row.label, models[row.equipment_id].name,
      labels[row.status], sources[row.source].url, row.page,
      row.facts.map((f) => sources[f.source].url + "#page=" + f.page).join(" | ")]);
  }
  const csv = entries.map((entry) => entry.map((value) => '"' + String(value).replaceAll('"','""') + '"').join(",")).join("\r\n");
  const url = URL.createObjectURL(new Blob(["\ufeff", csv], {type:"text/csv;charset=utf-8"}));
  Object.assign(document.createElement("a"), {href:url, download:"medtech-matriz.csv"}).click();
  setTimeout(() => URL.revokeObjectURL(url), 1000);
});
byId("products").innerHTML = data.equipment.map((model) =>
  '<article class="panel"><h3>' + escape(model.name) + "</h3><p>" + escape(model.notes) + "</p>" +
  data.facts.filter((fact) => fact.equipment_id === model.id && ["monitor","secondary"].includes(fact.feature)).map((fact) =>
    "<p>" + (fact.feature === "monitor" ? "Monitor" : "Segunda pantalla") + " · " +
    escape(format(fact.value, fact.unit)) + (fact.scope === "optional" ? " opcional" : "") + "</p>").join("") +
  cite(model.source,  model.id === "v7" ? 9 : 3) + "</article>").join("");
renderMatrix();
renderPurchases();
renderCost();
