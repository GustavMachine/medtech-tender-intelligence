import pytest

from medtech.engine import eligibility, evaluate, normalize, rank, tco


def test_units_and_invalid_dimension():
    assert normalize(21, "in", "mm") == pytest.approx(533.4)
    assert normalize(1000, "kHz", "MHz") == 1
    with pytest.raises(ValueError):
        normalize(1, "MHz", "mm")


def test_ranges_and_single_end_tolerance():
    rule = {"op": "covers", "target": [5, 12], "unit": "MHz", "tolerance": 1}
    assert evaluate(rule, [{"value": [6000, 12000], "unit": "kHz"}])[0] == "pass"
    assert evaluate(rule, [{"value": [5, 11], "unit": "MHz"}])[0] == "pass"
    assert evaluate(rule, [{"value": [6, 11], "unit": "MHz"}])[0] == "fail"
    assert evaluate(rule, [{"value": [9, 2], "unit": "MHz"}])[0] == "review"
    assert evaluate(rule, [{"value": [2, 13], "unit": "MHz", "scope": "bandwidth"}])[0] == "review"


def test_adverse_missing_and_conflicting_values():
    rule = {"op": "gte", "target": 12, "unit": "in"}
    assert evaluate(rule, [])[0] == "missing"
    assert evaluate(rule, [{"value": 11, "unit": "in"}])[0] == "fail"
    assert evaluate(rule, [{"value": 14, "unit": "in", "scope": "optional"}])[0] == "review"
    assert evaluate(rule, [{"value": 14, "unit": "in"}, {"value": 13, "unit": "in"}])[0] == "review"
    assert evaluate(rule, [{"value": 14, "unit": "in"}, {"value": 35.56, "unit": "cm"}])[0] == "pass"


def test_mandatory_gate_ignores_scores_and_optional_gaps():
    rows = [{"mandatory": True, "status": "pass"}, {"mandatory": False, "status": "fail"}]
    assert eligibility(rows, complete=True) == "eligible"
    assert eligibility(rows, complete=False) == "pending"
    rows[0]["status"] = "missing"
    assert eligibility(rows, complete=True) == "pending"
    rows[0]["status"] = "fail"
    assert eligibility(rows, complete=True) == "ineligible"


def test_tco_is_blank_aware_and_discounted():
    assert tco([100, None], [0], 2, 0)["total"] is None
    assert tco([100, 0], [0], 2, 0)["total"] == 100
    assert tco([100], [10], 2, .1)["total"] == pytest.approx(117.3553719)
    with pytest.raises(ValueError):
        tco([100], [-10], 2, 0)


def test_rank_filters_gate_and_requires_comparable_complete_inputs():
    a = {"id": "a", "gate": "eligible", "cost": 100, "quality": .5}
    b = {"id": "b", "gate": "eligible", "cost": 200, "quality": 1}
    c = {"id": "c", "gate": "pending", "cost": 1, "quality": 1}
    assert [r["id"] for r in rank([a, b, c], .2)] == ["a", "b"]
    assert [r["id"] for r in rank([a, b, c], .9)] == ["b", "a"]
    assert rank([a, {**b, "cost": None}], .5) == []
