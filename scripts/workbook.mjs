import { readFile, mkdir } from "node:fs/promises";
import { createRequire } from "node:module";
import { join } from "node:path";
import { pathToFileURL } from "node:url";

const modules = process.env.MEDTECH_NODE_MODULES;
const api = modules
  ? await import(pathToFileURL(createRequire(join(modules, "_medtech.cjs")).resolve("@oai/artifact-tool")).href)
  : await import("@oai/artifact-tool");
const { Workbook, SpreadsheetFile } = api;
const d = JSON.parse(await readFile("build/portfolio.json", "utf8"));
const book = Workbook.create();
const make = (name) => book.worksheets.add(name);
const overview = make("Resumen");
const matrix = make("Matriz");
const model = make("Comparador");
const tco = make("TCO");
const sensitivity = make("Sensibilidad");
const market = make("Compras");
const sources = make("Fuentes");
make("Tabla dinamica");
const cases = Object.fromEntries(d.cases.map((item) => [item.id,item.name]));
const models = Object.fromEntries(d.equipment.map((item) => [item.id,item.name]));
const source = Object.fromEntries(d.sources.map((item) => [item.id,item]));
const moneyFormat = '"S/ " #,##0.00;[Red]("S/ " #,##0.00);"S/ " 0.00';
const statuses = Object.keys(d.labels);
const gate = {pending:"Validación pendiente", eligible:"Elegible", ineligible:"No elegible"};
const widths = (sheet, sizes) => sizes.forEach((size, i) => {
  sheet.getRangeByIndexes(0, i, 1, 1).format.columnWidth = size;
});
const values = (sheet, row, col, rows) => {
  sheet.getRangeByIndexes(row - 1, col - 1, rows.length, rows[0].length).values = rows;
};
const formula = (sheet, cell, f) => { sheet.getRange(cell).formulas = [[f]]; };
function header(sheet, row, texts) {
  values(sheet, row, 1, [texts]);
  const range = sheet.getRangeByIndexes(row-1,0,1,texts.length);
  range.format.fill = "#102B43";
  range.format.font.color = "#FFFFFF";
  range.format.font.bold = true;
  range.format.rowHeight = 27;
}
function table(sheet, name, headerRow, headings, rows, sizes) {
  header(sheet, headerRow, headings);
  values(sheet, headerRow+1, 1, rows);
  widths(sheet, sizes);
  const range = sheet.getRangeByIndexes(headerRow-1,0,rows.length+1,headings.length);
  const t = sheet.tables.add(range.address.split("!").at(-1), true, name);
  t.style = "TableStyleMedium2";
  sheet.freezePanes.freezeRows(headerRow);
}
function title(sheet, message, caption, terminal) {
  sheet.showGridLines = false;
  sheet.getRange("A1:" + terminal + "1").merge();
  sheet.getRange("A2:" + terminal + "2").merge();
  values(sheet,1,1,[[message],[caption]]);
  sheet.getRange("A1").format.font.size = 17;
  sheet.getRange("A1").format.font.bold = true;
  sheet.getRange("A1").format.font.color = "#102B43";
  sheet.getRange("A1").format.rowHeight = 27;
  sheet.getRange("A2").format.font.color = "#475E72";
  sheet.getRange("A2").format.rowHeight = 22;
}
const displayed = (value, unit) => value === null ? "" :
  (Array.isArray(value) ? value.join("–") : String(value)) + (unit ? " " + unit : "");
const location = (id, page) => source[id].url + (page ? "#page=" + page : "");
const sourceRows = d.matrix.map((r) => [
  cases[r.case_id], r.id, r.label, models[r.equipment_id], r.mandatory ? "Sí" : "No",
  d.labels[r.status], displayed(r.target,r.unit), r.reason,
  location(r.source,r.page), r.facts.map((f) => location(f.source,f.page)).join(" | ")
]);
title(matrix, "Matriz documental", "Filtre por caso, equipo o estado. Las últimas columnas enlazan evidencia y cláusula.", "J");
table(matrix,"tblMatriz",4,["Caso","Código","Criterio","Equipo","Obligatorio","Estado","Umbral","Motivo","Fuente criterio","Fuente equipo"],
  sourceRows,[25,11,58,29,15,27,17,62,42,42]);
for (const [label, fill] of Object.entries({"Cumple":"#D3F0E5","No cumple":"#FCE2DB","Requiere revisión técnica":"#FAEDC9"})) {
  matrix.getRange("F5:F" + (sourceRows.length+4)).conditionalFormats.add("containsText", {text:label,format:{fill}});
}
title(overview,"MedTech Tender Intelligence","Evaluación documental de ecógrafos · Perú","H");
widths(overview,[27,30,13,13,28,22,24,19]);
overview.getRange("B4").values = [[d.cases[0].name]];
overview.getRange("B4").dataValidation = {rule:{type:"list",values:d.cases.map((c) => c.name)}};
overview.getRange("B4").format.fill = "#E3F4FC";
values(overview,4,1,[["Caso activo"]]);
header(overview,6,["Equipo","Puerta obligatoria",...statuses.map((s) => d.labels[s]),"Total Excel","Control Python"]);
const last = sourceRows.length + 4;
for (const [i,e] of d.equipment.entries()) {
  const row = i+7;
  values(overview,row,1,[[e.name]]);
  const criteria = 'Matriz!$A$5:$A$'+last+',$B$4,Matriz!$D$5:$D$'+last+',$A'+row;
  formula(overview, "B"+row, '=IF(COUNTIFS('+criteria+',Matriz!$E$5:$E$'+last+',"Sí",Matriz!$F$5:$F$'+last+',"No cumple")>0,"No elegible","Validación pendiente")');
  for (const [index,status] of statuses.entries()) {
    const col = "CDEF"[index];
    formula(overview,col+row, '=COUNTIFS('+criteria+',Matriz!$F$5:$F$'+last+','+col+'$6)');
  }
  formula(overview,"G"+row,"=SUM(C"+row+":F"+row+")");
  const [a,b] = d.cases.map((c) => d.summary.find((s) => s.case_id===c.id && s.equipment_id===e.id));
  const check = (s) => statuses.map((key,j) => "CDEF"[j]+row+"="+s[key]).join(",");
  formula(overview,"H"+row,'=IF(IF($B$4="'+cases[a.case_id]+'",AND('+check(a)+'),AND('+check(b)+')),"OK","Revisar")');
}
header(overview,11,["Resultado de referencia","Dato"]);
values(overview,12,1,[["Lote PMESUT · 23 mar 2026", 560000],["Alcance","Equipo, accesorios y servicios"],["TCO de los catálogos","Pendiente de costos verificables"]]);
overview.getRange("B12").setNumberFormat(moneyFormat);
overview.getRange("A15:H15").merge();
values(overview,15,1,[["Consulte Matriz para los requisitos, TCO para simular costos y Tabla dinamica para agregar estados."]]);
title(model,"Comparador de equipos","Valores de catálogo por configuración. Consulte el documento antes de acreditar una oferta.","G");
table(model,"tblCatalogo",4,["Equipo","Característica","Valor","Base","Nota","Fuente","Página"],d.facts.map((f) =>
  [models[f.equipment_id],f.feature,displayed(f.value,f.unit),f.scope,f.note,location(f.source,f.page),f.page]),[29,23,27,16,83,50,11]);
title(tco,"Costo total de propiedad","Importes editables en PEN. Introduzca 0 cuando el rubro no genere costo.","G");
widths(tco,[33,21,19,56,21,19,56]);
values(tco,4,1,[["Horizonte (años)",5],["Tasa de descuento",.08],["Presupuesto (PEN)",null]]);
tco.getRange("B5").setNumberFormat("0.0%");
tco.getRange("B6").setNumberFormat(moneyFormat);
tco.getRange("B4:B6").format.fill = "#E3F4FC";
tco.getRange("B4").dataValidation = {rule:{type:"whole",operator:"between",formula1:1,formula2:40}};
tco.getRange("B5").dataValidation = {rule:{type:"decimal",operator:"between",formula1:0,formula2:1}};
header(tco,8,["Rubro","Escenario A","Base A","Referencia A","Escenario B","Base B","Referencia B"]);
values(tco,9,1,["Adquisición","Instalación","Capacitación","Mantenimiento anual","Consumibles anuales","Operación anual"].map(
  (label) => [label,null,"Hipótesis",null,null,"Hipótesis",null]));
for (const [cost, basis, citation] of [["B","C","D"],["E","F","G"]]) {
  tco.getRange(cost+"9:"+citation+"14").format.fill = "#E3F4FC";
  tco.getRange(cost+"9:"+cost+"14").setNumberFormat(moneyFormat);
  tco.getRange(cost+"9:"+cost+"14").dataValidation = {rule:{type:"decimal",operator:"greaterThanOrEqual",formula1:0}};
  tco.getRange(basis+"9:"+basis+"14").dataValidation = {rule:{type:"list",values:["Hipótesis","Estimación","Documentado"]}};
  formula(tco,cost+"16","=SUM("+cost+"9:"+cost+"11)");
  formula(tco,cost+"17","=SUM("+cost+"12:"+cost+"14)");
  formula(tco,cost+"18",'=IF(OR(COUNT($B$4:$B$5)<>2,$B$4<1,$B$4>40,$B$4<>INT($B$4),$B$5<0,$B$5>1),"",IF($B$5=0,$B$4,(1-(1+$B$5)^(-$B$4))/$B$5))');
  formula(tco,cost+"19",'=IF(COUNT('+cost+'18)=0,"",'+cost+'16+'+cost+'17*'+cost+'18)');
  formula(tco,cost+"20",'=IF(OR(COUNT('+cost+'9:'+cost+'14)<>6,MIN('+cost+'9:'+cost+'14)<0,COUNT('+cost+'19)=0),"Pendiente",'+cost+'19)');
  formula(tco,cost+"21",'=IF(OR(COUNT($B$6)=0,COUNT('+cost+'20)=0),"Pendiente",$B$6-'+cost+'20)');
  tco.getRange(cost+"16:"+cost+"21").setNumberFormat(moneyFormat);
  tco.getRange(cost+"18").setNumberFormat("0.0000");
}
values(tco,16,1,[["Costos iniciales conocidos"],["Costo anual conocido"],["Factor de descuento"],["Subtotal de valores conocidos"],["TCO completo"],["Presupuesto menos TCO"]]);
tco.getRange("A20:G21").format.fill = "#D8ECEE";
tco.getRange("A20:G21").format.font.bold = true;
title(sensitivity,"Sensibilidad de ponderaciones","Solo se puntúan alternativas con elegibilidad y datos económicos comparables.","D");
widths(sensitivity,[23,23,32,60]);
header(sensitivity,4,["Peso técnico","Peso económico","Alternativas clasificadas","Diagnóstico"]);
values(sensitivity,5,1,d.sensitivity.map(({quality_weight}) => [quality_weight]));
for (let i=5;i<10;i++) {
  formula(sensitivity,"B"+i,"=1-A"+i);
  formula(sensitivity,"C"+i,'=COUNTIF(Resumen!$B$7:$B$8,"Elegible")');
  formula(sensitivity,"D"+i,'=IF(C'+i+'<1,"Sin alternativas elegibles","Completar costos y criterios comparables")');
}
sensitivity.getRange("A5:B9").setNumberFormat("0%");
title(market,"Compras públicas observadas","Muestra documental. Las bases monetarias y los alcances difieren.","J");
table(market,"tblCompras",4,["Fecha","Comprador","Proveedor","Objeto","Categoría","Importe","Moneda","Base","Alcance","Fuente"],d.purchases.map((p) =>
  [p.date,p.buyer,p.supplier,p.description,p.category,p.amount,p.currency,p.basis,p.scope,location(p.source,p.page)]),
  [15,49,31,62,18,21,11,33,42,49]);
market.getRange("F5:F"+(d.purchases.length+4)).setNumberFormat("#,##0.00");
title(sources,"Fuentes documentales","Los documentos originales se consultan en los repositorios de sus editores.","F");
table(sources,"tblFuentes",4,["ID","Editor","Documento","Fecha","URL","SHA-256"],d.sources.map((s) =>
  [s.id,s.publisher,s.title,s.date,s.url,s.sha256]),[19,34,49,16,62,67]);
for (const sheet of [overview,matrix,model,tco,sensitivity,market,sources]) {
  const region = sheet.getUsedRange();
  region.format.font.name = "Aptos";
  region.format.verticalAlignment = "center";
}
book.worksheets.setActiveWorksheet("Resumen");
await mkdir("docs/deliverables",{recursive:true});
const output = await SpreadsheetFile.exportXlsx(book);
await output.save("docs/deliverables/evaluacion.xlsx");
