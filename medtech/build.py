"""Build the relational audit trail and static dashboard data."""
import argparse
import csv
import json
import sqlite3
from collections import Counter, defaultdict
from itertools import combinations
from pathlib import Path

from medtech.engine import LABELS, comparable_purchases, eligibility, evaluate, rank

ROOT = Path(__file__).resolve().parents[1]
SCHEMA = """
PRAGMA foreign_keys = ON;
CREATE TABLE source (
  id TEXT PRIMARY KEY, title TEXT NOT NULL, publisher TEXT NOT NULL,
  date TEXT, url TEXT NOT NULL, sha256 TEXT, pages INTEGER
);
CREATE TABLE study (id TEXT PRIMARY KEY, name TEXT NOT NULL, title TEXT NOT NULL,
  source TEXT NOT NULL REFERENCES source(id), complete INTEGER NOT NULL);
CREATE TABLE equipment (id TEXT PRIMARY KEY, name TEXT NOT NULL,
  maker TEXT NOT NULL, source TEXT NOT NULL REFERENCES source(id), notes TEXT NOT NULL);
CREATE TABLE requirement (
  case_id TEXT NOT NULL REFERENCES study(id), id TEXT NOT NULL, feature TEXT NOT NULL,
  label TEXT NOT NULL, op TEXT NOT NULL, target TEXT, unit TEXT NOT NULL,
  mandatory INTEGER NOT NULL, scope TEXT NOT NULL, tolerance REAL NOT NULL,
  source TEXT NOT NULL REFERENCES source(id), page INTEGER NOT NULL CHECK (page > 0),
  PRIMARY KEY (case_id, id)
);
CREATE TABLE evidence (
  id INTEGER PRIMARY KEY, equipment_id TEXT NOT NULL REFERENCES equipment(id),
  feature TEXT NOT NULL, value TEXT, unit TEXT NOT NULL, scope TEXT NOT NULL,
  note TEXT NOT NULL, source TEXT NOT NULL REFERENCES source(id),
  page INTEGER NOT NULL CHECK (page > 0)
);
CREATE TABLE assessment (
  case_id TEXT NOT NULL, requirement_id TEXT NOT NULL,
  equipment_id TEXT NOT NULL REFERENCES equipment(id),
  status TEXT NOT NULL CHECK (status IN ('pass','fail','missing','review')), reason TEXT NOT NULL,
  PRIMARY KEY (case_id, requirement_id, equipment_id),
  FOREIGN KEY (case_id,requirement_id) REFERENCES requirement(case_id,id)
);
CREATE TABLE assessment_evidence (
  case_id TEXT, requirement_id TEXT, equipment_id TEXT,
  evidence_id INTEGER NOT NULL REFERENCES evidence(id),
  PRIMARY KEY (case_id,requirement_id,equipment_id,evidence_id),
  FOREIGN KEY (case_id,requirement_id,equipment_id)
    REFERENCES assessment(case_id,requirement_id,equipment_id)
);
CREATE TABLE purchase (
  id TEXT PRIMARY KEY, date TEXT NOT NULL, buyer TEXT NOT NULL, supplier TEXT,
  description TEXT NOT NULL, category TEXT NOT NULL, amount REAL NOT NULL CHECK (amount >= 0),
  currency TEXT NOT NULL, basis TEXT NOT NULL, scope TEXT NOT NULL, quantity INTEGER,
  source TEXT NOT NULL REFERENCES source(id), page INTEGER
);
CREATE VIEW matrix AS
  SELECT a.*, a.case_id || ':' || a.requirement_id AS rule_key,
         r.label AS requirement, r.mandatory, r.source AS rule_source, r.page AS rule_page
  FROM assessment a JOIN requirement r ON r.case_id=a.case_id AND r.id=a.requirement_id;
CREATE VIEW coverage AS
  SELECT case_id,equipment_id,status,COUNT(*) AS requirements
  FROM assessment GROUP BY case_id,equipment_id,status;
"""


def load_catalog(path=ROOT / "data/catalog.json"):
    catalog = json.loads(path.read_text(encoding="utf-8"))
    sources = {item["id"]: item for item in catalog["sources"]}
    for item in catalog["requirements"] + catalog["facts"] + catalog["purchases"]:
        max_page = sources[item["source"]]["pages"]
        page = item.get("page")
        if page is not None and (type(page) is not int or page < 1 or max_page and page > max_page):
            raise ValueError(f"Invalid document page: {item}")
    return catalog


def assess(catalog):
    evidence = defaultdict(list)
    for fact in catalog["facts"]:
        evidence[fact["equipment_id"], fact["feature"]].append(fact)
    complete = {case["id"]: case["complete"] for case in catalog["cases"]}
    matrix = []
    summary = []
    for case_id, is_complete in complete.items():
        rules = [r for r in catalog["requirements"] if r["case_id"] == case_id]
        for model in catalog["equipment"]:
            rows = []
            for rule in rules:
                facts = evidence[model["id"], rule["feature"]]
                status, reason = evaluate(rule, facts)
                rows.append({
                    **rule, "equipment_id": model["id"], "status": status,
                    "reason": reason, "facts": facts,
                })
            matrix.extend(rows)
            counts = Counter(row["status"] for row in rows)
            summary.append({
                "case_id": case_id, "equipment_id": model["id"],
                "gate": eligibility(rows, complete=is_complete),
                **{key: counts.get(key, 0) for key in LABELS},
            })
    return matrix, summary


def insert(connection, table, columns, rows):
    names = ",".join(columns)
    placeholders = ",".join("?" for _ in columns)
    connection.executemany(
        f"INSERT INTO {table} ({names}) VALUES ({placeholders})",
        ([row[column] for column in columns] for row in rows),
    )


def write_database(path, catalog, matrix):
    # Rebuild beside the final file so a failed validation preserves the previous database.
    path.parent.mkdir(parents=True, exist_ok=True)
    temporary = path.with_suffix(".tmp")
    temporary.unlink(missing_ok=True)
    connection = sqlite3.connect(temporary)
    try:
        connection.executescript(SCHEMA)
        with connection:
            insert(connection, "source", tuple(catalog["sources"][0]), catalog["sources"])
            insert(connection, "study", ("id", "name", "title", "source", "complete"), catalog["cases"])
            insert(connection, "equipment", tuple(catalog["equipment"][0]), catalog["equipment"])
            rules = [
                {"tolerance": 0, **rule, "target": json.dumps(rule["target"])}
                for rule in catalog["requirements"]
            ]
            insert(connection, "requirement", tuple(rules[0]), rules)
            numbered = [
                {"id": i, **fact, "value": json.dumps(fact["value"], ensure_ascii=False)}
                for i, fact in enumerate(catalog["facts"], 1)
            ]
            insert(connection, "evidence", tuple(numbered[0]), numbered)
            mapped = [{**row, "requirement_id": row["id"]} for row in matrix]
            keys = ("case_id", "requirement_id", "equipment_id")
            insert(connection, "assessment", (*keys, "status", "reason"), mapped)
            fact_ids = {id(fact): n for n, fact in enumerate(catalog["facts"], 1)}
            links = [
                {**row, "evidence_id": fact_ids[id(fact)]}
                for row in mapped for fact in row["facts"]
            ]
            insert(connection, "assessment_evidence", (*keys, "evidence_id"), links)
            insert(connection, "purchase", tuple(catalog["purchases"][0]), catalog["purchases"])
        assert connection.execute("PRAGMA integrity_check").fetchone() == ("ok",)
        assert not connection.execute("PRAGMA foreign_key_check").fetchall()
    finally:
        connection.close()
    temporary.replace(path)


def write_csv(path, rows):
    with path.open("w", encoding="utf-8-sig", newline="") as stream:
        writer = csv.DictWriter(stream, fieldnames=tuple(rows[0]))
        writer.writeheader()
        writer.writerows(rows)


def export(path=ROOT / "build", web=ROOT / "docs/data"):
    catalog = load_catalog()
    matrix, summary = assess(catalog)
    write_database(path / "medtech.sqlite", catalog, matrix)
    with sqlite3.connect(path / "medtech.sqlite") as connection:
        connection.row_factory = sqlite3.Row
        sql_counts = {
            (r["case_id"], r["equipment_id"], r["status"]): r["requirements"]
            for r in connection.execute("SELECT * FROM coverage")
        }
        for row in summary:
            for status in LABELS:
                assert row[status] == sql_counts.get((row["case_id"], row["equipment_id"], status), 0)
        tables = {
            "assessment": """SELECT case_id || ':' || requirement_id || ':' || equipment_id AS assessment_key,
                case_id, requirement_id, equipment_id, rule_key, status, reason, mandatory FROM matrix""",
            "assessment_evidence": """SELECT case_id || ':' || requirement_id || ':' || equipment_id AS assessment_key,
                evidence_id FROM assessment_evidence""",
            "requirement": "SELECT case_id || ':' || id AS rule_key, * FROM requirement",
            "source": "SELECT * FROM source",
            "evidence": "SELECT * FROM evidence",
            "study": "SELECT * FROM study",
            "equipment": "SELECT * FROM equipment",
            "purchase": "SELECT * FROM purchase",
        }
        for name, query in tables.items():
            write_csv(path / f"{name}.csv", [dict(row) for row in connection.execute(query)])
    variations = [
        {"quality_weight": weight, "ranked": rank(
            [{"id": row["equipment_id"], "gate": row["gate"], "cost": None, "quality": None}
             for row in summary if row["case_id"] == "pmesut"], weight)}
        for weight in (0, .25, .5, .75, 1)
    ]
    pairs = [
        [a["id"], b["id"]] for a, b in combinations(catalog["purchases"], 2)
        if comparable_purchases(a, b)
    ]
    web.mkdir(parents=True, exist_ok=True)
    payload = {**catalog, "matrix": matrix, "summary": summary, "labels": LABELS,
               "sensitivity": variations, "comparable_pairs": pairs}
    content = json.dumps(payload, ensure_ascii=False, separators=(",", ":"))
    (web / "portfolio.js").write_text(f"globalThis.portfolio = {content};\n", encoding="utf-8")
    (path / "portfolio.json").write_text(content + "\n", encoding="utf-8")
    return payload


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--build", type=Path, default=ROOT / "build")
    parser.add_argument("--web", type=Path, default=ROOT / "docs/data")
    arguments = parser.parse_args()
    output = export(arguments.build, arguments.web)
    print(f"Built {len(output['matrix'])} assessments and {len(output['purchases'])} purchase records.")
