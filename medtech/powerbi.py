"""Generate a portable Power BI project from the audited portfolio dataset."""
import base64
import csv
import io
import json

from medtech.build import ROOT, assess, load_catalog
from medtech.engine import LABELS

SCHEMA = "https://developer.microsoft.com/json-schemas/fabric/item/report/"


def write(path, data):
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(data, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")


def table(name, columns, rows, measures=()):
    stream = io.StringIO(newline="")
    writer = csv.DictWriter(stream, fieldnames=tuple(columns), extrasaction="ignore")
    writer.writeheader()
    writer.writerows(rows)
    encoded = base64.b64encode(stream.getvalue().encode("utf-8")).decode()
    types = {"string": "type text", "int64": "Int64.Type", "double": "type number"}
    type_map = ", ".join('{"' + key + '", ' + types[dtype] + "}" for key, dtype in columns.items())
    query = [
        "let",
        f'    Bytes = Binary.FromText("{encoded}", BinaryEncoding.Base64),',
        "    CSV = Csv.Document(Bytes, [Delimiter=\",\", Encoding=65001, QuoteStyle=QuoteStyle.Csv]),",
        "    Headers = Table.PromoteHeaders(CSV, [PromoteAllScalars=true]),",
        "    Typed = Table.TransformColumnTypes(Headers, {" + type_map + '}, "en-US")',
        "in",
        "    Typed",
    ]
    return {
        "name": name,
        "columns": [
            {"name": key, "sourceColumn": key, "dataType": dtype, "summarizeBy": "none",
             **({"dataCategory": "WebUrl"} if key == "URL" else {})}
            for key, dtype in columns.items()
        ],
        "partitions": [{"name": name, "mode": "import", "source": {"type": "m", "expression": query}}],
        "measures": [
            {"name": measure, "expression": expression, "formatString": fmt}
            for measure, expression, fmt in measures
        ],
    }


def relationship(fact, fk, dim, pk):
    return {"name": f"{fact}_{dim}", "fromTable": fact, "fromColumn": fk,
            "toTable": dim, "toColumn": pk, "crossFilteringBehavior": "oneDirection"}


def project_data():
    catalog = load_catalog()
    matrix, summary = assess(catalog)
    market = catalog["purchases"]
    buyers = sorted({row["buyer"] for row in market})
    suppliers = sorted({row["supplier"] or "Sin verificar" for row in market})
    uri = {source["id"]: source["url"] for source in catalog["sources"]}
    type_text = "string"
    text_fields = lambda *columns: dict.fromkeys(columns, type_text)
    compliance = [
        ("Evaluaciones", "COUNTROWS(Assessment)", "0"),
        ("Cumple", 'CALCULATE([Evaluaciones], KEEPFILTERS(Assessment[Status] = "Cumple")) + 0', "0"),
        ("No cumple", 'CALCULATE([Evaluaciones], KEEPFILTERS(Assessment[Status] = "No cumple")) + 0', "0"),
        ("Sin evidencia", 'CALCULATE([Evaluaciones], KEEPFILTERS(Assessment[Status] = "Información insuficiente")) + 0', "0"),
        ("Revisión técnica", 'CALCULATE([Evaluaciones], KEEPFILTERS(Assessment[Status] = "Requiere revisión técnica")) + 0', "0"),
        ("% evidencia favorable", "DIVIDE([Cumple], [Evaluaciones])", "0.0%"),
    ]
    tables = [
        table("Study", text_fields("ID","Caso"), [{"ID":c["id"],"Caso":c["name"]} for c in catalog["cases"]]),
        table("Equipment", text_fields("ID","Equipo","Fabricante"),
              [{"ID":e["id"],"Equipo":e["name"],"Fabricante":e["maker"]} for e in catalog["equipment"]]),
        table("Requirement", text_fields("ID","StudyID","Criterio","Código","URL"),
              [{"ID":r["case_id"]+":"+r["id"],"StudyID":r["case_id"],"Criterio":r["label"],
                "Código":r["id"],"URL":uri[r["source"]]+"#page="+str(r["page"])}
               for r in catalog["requirements"]]),
        table("Assessment", text_fields("RequirementID","EquipmentID","Obligatorio","Status","Motivo","Evidencia"),
              [{"RequirementID":r["case_id"]+":"+r["id"], "EquipmentID":r["equipment_id"],
                "Obligatorio":"Sí" if r["mandatory"] else "No", "Status":LABELS[r["status"]],
                "Motivo":r["reason"], "Evidencia":" | ".join(
                    uri[f["source"]]+"#page="+str(f["page"]) for f in r["facts"])}
               for r in matrix], compliance),
        table("Buyer", text_fields("Institución"), [{"Institución":buyer} for buyer in buyers]),
        table("Supplier", text_fields("Proveedor"), [{"Proveedor":supplier} for supplier in suppliers]),
        table("Purchase", {**text_fields("ID","Fecha","Institución","Proveedor","Objeto","Categoría","Moneda","Base","Alcance","URL"), "Importe":"double"},
              [{"ID":p["id"],"Fecha":p["date"],"Institución":p["buyer"],
                "Proveedor":p["supplier"] or "Sin verificar","Objeto":p["description"],
                "Categoría":p["category"],"Moneda":p["currency"],"Base":p["basis"],"Alcance":p["scope"],
                "Importe":p["amount"],"URL":uri[p["source"]]+("#page="+str(p["page"]) if p["page"] else "")}
               for p in market], [
                ("Observaciones", "COUNTROWS(Purchase)", "0"),
                ("Importe individual", "IF(HASONEVALUE(Purchase[ID]), MAX(Purchase[Importe]))", "#,##0.00")
              ]),
        table("Economics", {"EquipmentID":"string","Elegibilidad":"string","Base":"string","TCO_PEN":"double"},
              [{"EquipmentID":e["equipment_id"],"Elegibilidad":{"pending":"Pendiente","eligible":"Elegible",
                  "ineligible":"No elegible"}[e["gate"]], "Base":"Sin costos verificables","TCO_PEN":None}
               for e in summary if e["case_id"] == "pmesut"], [
                ("TCO verificado PEN", "IF(HASONEVALUE(Equipment[ID]), MAX(Economics[TCO_PEN]))", "#,##0.00"),
                ("Alternativas elegibles", 'CALCULATE(COUNTROWS(Economics), Economics[Elegibilidad] = "Elegible") + 0', "0"),
              ]),
    ]
    relationships = [
        relationship("Requirement", "StudyID", "Study", "ID"),
        relationship("Assessment", "RequirementID", "Requirement", "ID"),
        relationship("Assessment", "EquipmentID", "Equipment", "ID"),
        relationship("Purchase", "Institución", "Buyer", "Institución"),
        relationship("Purchase", "Proveedor", "Supplier", "Proveedor"),
        relationship("Economics", "EquipmentID", "Equipment", "ID"),
    ]
    return {"name":"MedTech","compatibilityLevel":1600,
            "model":{"culture":"es-PE","sourceQueryCulture":"en-US",
                     "defaultPowerBIDataSourceVersion":"powerBI_V3", "tables":tables,
                     "relationships":relationships,
                     "annotations":[{"name":"PBI_QueryOrder","value":json.dumps([t["name"] for t in tables])}]}}


def literal(value):
    return {"expr":{"Literal":{"Value":"'" + value.replace("'", "''") + "'"}}}


def visual(path, name, title, frame, fields):
    x, y, w, h = frame
    projections = [
        {"field": {kind: {"Expression": {"SourceRef": {"Entity": entity}}, "Property": field}},
         "queryRef": entity+"."+field, "nativeQueryRef": field}
        for entity, field, kind in fields
    ]
    write(path / "visuals" / name / "visual.json", {
        "$schema":SCHEMA+"definition/visualContainer/2.7.0/schema.json", "name":name,
        "position":{"x":x,"y":y,"z":y,"height":h,"width":w,"tabOrder":y},
        "visual":{"visualType":"tableEx","query":{"queryState":{"Values":{"projections":projections}}},
                  "visualContainerObjects":{
                      "title":[{"properties":{"show":{"expr":{"Literal":{"Value":"true"}}},"text":literal(title)}}]
                  }},
    })


def build(directory=ROOT / "powerbi"):
    report = directory / "MedTech.Report"
    model = directory / "MedTech.SemanticModel"
    write(directory/"MedTech.pbip", {
        "$schema":"https://developer.microsoft.com/json-schemas/fabric/pbip/pbipProperties/1.0.0/schema.json",
        "version":"1.0","artifacts":[{"report":{"path":"MedTech.Report"}}],"settings":{"enableAutoRecovery":True},
    })
    write(report/"definition.pbir", {
        "$schema":SCHEMA+"definitionProperties/2.0.0/schema.json",
        "version":"4.0","datasetReference":{"byPath":{"path":"../MedTech.SemanticModel"}},
    })
    write(model/"definition.pbism", {
        "$schema":"https://developer.microsoft.com/json-schemas/fabric/item/semanticModel/definitionProperties/1.0.0/schema.json",
        "version":"1.0","settings":{},
    })
    write(model/"model.bim", project_data())
    definition = report/"definition"
    write(definition/"version.json", {"$schema":SCHEMA+"definition/versionMetadata/1.0.0/schema.json","version":"2.0.0"})
    write(definition/"report.json", {
        "$schema":SCHEMA+"definition/report/2.0.0/schema.json",
        "themeCollection":{"baseTheme":{"name":"CY24SU06","reportVersionAtImport":{"visual":"1.8.42",
            "report":"2.0.42","page":"1.3.42"},"type":"SharedResources"}},
        "resourcePackages":[{"name":"SharedResources","type":"SharedResources",
            "items":[{"name":"CY24SU06","path":"BaseThemes/CY24SU06.json","type":"BaseTheme"}]}],
    })
    pages = definition/"pages"
    page_order = ("Compliance","Economics","Purchases")
    write(pages/"pages.json", {"$schema":SCHEMA+"definition/pagesMetadata/1.0.0/schema.json",
                              "pageOrder":page_order,"activePageName":page_order[0]})
    for name, display in zip(page_order, ("Cumplimiento técnico","Costos y elegibilidad","Compras observadas"), strict=True):
        write(pages/name/"page.json", {"$schema":SCHEMA+"definition/page/2.0.0/schema.json",
                                      "name":name,"displayName":display,"displayOption":"FitToPage",
                                      "width":1280,"height":720})
    def cols(table_name, *fields):
        return [(table_name, field, "Column") for field in fields]

    def measures(table_name, *fields):
        return [(table_name, field, "Measure") for field in fields]

    visual(pages/"Compliance", "summary", "Cobertura por caso y equipo", (22,20,1234,220),
           cols("Study","Caso")+cols("Equipment","Equipo")+measures(
               "Assessment","Evaluaciones","Cumple","No cumple","Sin evidencia","Revisión técnica"))
    visual(pages/"Compliance", "matrix", "Matriz documental", (22,260,1234,430),
           cols("Study","Caso")+cols("Equipment","Equipo")+cols("Requirement","Código","Criterio","URL")+
           cols("Assessment","Status","Motivo"))
    visual(pages/"Economics", "cost", "PMESUT · configuración pendiente", (22,20,1234,300),
           cols("Equipment","Equipo")+cols("Economics","Elegibilidad","Base")+
           measures("Economics","TCO verificado PEN","Alternativas elegibles"))
    visual(pages/"Purchases", "observations", "Observaciones por registro y base monetaria", (22,20,1234,660),
           cols("Purchase","Fecha","Objeto","Institución","Proveedor","Base","Moneda","Importe","URL"))


if __name__ == "__main__":
    build()
