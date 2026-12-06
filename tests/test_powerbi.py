import base64
import csv
import io
import re

from medtech.build import assess, load_catalog
from medtech.engine import LABELS
from medtech.powerbi import build, project_data


def partition_rows(table):
    m = "\n".join(table["partitions"][0]["source"]["expression"])
    payload = re.search(r'Binary\.FromText\("([A-Za-z0-9+/=]+)"', m)
    assert payload
    return list(csv.DictReader(io.StringIO(base64.b64decode(payload[1]).decode())))


def test_power_bi_partition_matches_engine_and_retains_missing_tco(tmp_path):
    tables = {t["name"]: t for t in project_data()["model"]["tables"]}
    matrix, _ = assess(load_catalog())
    expected = {(r["case_id"] + ":" + r["id"], r["equipment_id"]): LABELS[r["status"]] for r in matrix}
    actual = {(r["RequirementID"], r["EquipmentID"]): r["Status"] for r in partition_rows(tables["Assessment"])}
    assert len(actual) == len(matrix)
    assert actual == expected
    costs = partition_rows(tables["Economics"])
    assert len(costs) == 2 and all(r["TCO_PEN"] == "" for r in costs)
    assert len(partition_rows(tables["Purchase"])) == 5
    build(tmp_path)
    assert (tmp_path / "MedTech.pbip").is_file()
    assert len(list((tmp_path / "MedTech.Report").rglob("visual.json"))) == 4
