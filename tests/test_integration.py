import json
import sqlite3

from medtech.build import assess, export, load_catalog


def test_audited_lot_and_catalog_evidence():
    data = load_catalog()
    award = next(row for row in data["purchases"] if row["id"] == "pmesut-5")
    assert (award["amount"], award["currency"], award["quantity"], award["page"]) == (560000, "PEN", 1, 1)
    rows, summaries = assess(data)
    screens = [row for row in rows if row["case_id"] == "pmesut" and row["id"] in ("A02a", "A02b")]
    assert len(screens) == 4
    assert all(row["page"] == 1 and row["status"] == "pass" and row["facts"] for row in screens)
    assert {row["gate"] for row in summaries} == {"pending"}


def test_sql_csv_and_web_reconciliation(tmp_path):
    output = tmp_path / "build"
    web = tmp_path / "web"
    result = export(output, web)
    assert not result["comparable_pairs"]
    data = json.loads((output / "portfolio.json").read_text(encoding="utf-8"))
    assert data["summary"] == result["summary"]
    with sqlite3.connect(output / "medtech.sqlite") as db:
        assert db.execute("SELECT COUNT(*) FROM matrix").fetchone() == (len(result["matrix"]),)
        assert db.execute("PRAGMA foreign_key_check").fetchall() == []
        assert db.execute("SELECT COUNT(*) FROM assessment_evidence").fetchone() == (
            sum(len(row["facts"]) for row in result["matrix"]),
        )
    assert (web / "portfolio.js").read_text(encoding="utf-8").startswith("globalThis.portfolio")
