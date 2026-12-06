"""Deterministic documentary screening and scenario math."""
from collections.abc import Mapping, Sequence
from math import isclose, isfinite

UNITS = {
    "in": ("length", 25.4), "cm": ("length", 10), "mm": ("length", 1),
    "MHz": ("frequency", 1000), "kHz": ("frequency", 1),
    "TB": ("storage", 1000), "GB": ("storage", 1),
    **{unit: (unit, 1) for unit in ("dB", "count", "deg", "months", "days", "year")},
}
LABELS = {
    "pass": "Cumple", "fail": "No cumple", "missing": "Información insuficiente",
    "review": "Requiere revisión técnica",
}
ALIASES = {"store": "storage", "store or storage": "storage"}


def number(value):
    if isinstance(value, bool) or not isinstance(value, (int, float)) or not isfinite(value):
        raise ValueError("Expected finite number")
    return float(value)


def normalize(value, source, target):
    n = number(value)
    if source == target and source in UNITS:
        return n
    if source not in UNITS or target not in UNITS or UNITS[source][0] != UNITS[target][0]:
        raise ValueError(f"Incompatible units: {source}, {target}")
    return n * UNITS[source][1] / UNITS[target][1]


def at_least(value, target):
    return value >= target or isclose(value, target, rel_tol=1e-12, abs_tol=1e-12)


def term(value):
    normalized = value.strip().casefold()
    return ALIASES.get(normalized, normalized)


def normalized(value, source, target):
    if isinstance(value, list):
        if len(value) != 2:
            raise ValueError("Expected a two-endpoint interval")
        low, high = (normalize(item, source, target) for item in value)
        if low > high:
            raise ValueError("Interval endpoints are reversed")
        return low, high
    if not target:
        if isinstance(value, (str, bool)):
            return term(value) if isinstance(value, str) else value
        raise ValueError("Expected a text or boolean value")
    return normalize(value, source, target)


def match(rule, value):
    op, target = rule["op"], rule["target"]
    if op == "gte":
        return at_least(value, target)
    if op == "lte":
        return at_least(target, value)
    if op == "eq":
        if type(value) is not type(target) and not rule["unit"]:
            raise ValueError("Evidence has the wrong type")
        if rule["unit"]:
            return isclose(value, number(target), rel_tol=1e-12, abs_tol=1e-12)
        return value == (term(target) if isinstance(target, str) else target)
    if op == "within":
        return at_least(value, target[0]) and at_least(target[1], value)
    if op == "covers":
        low, high = value
        required_low, required_high = target
        tolerance = rule.get("tolerance", 0)
        if at_least(required_low, low):
            return at_least(high, required_high - tolerance)
        return at_least(required_low + tolerance, low) and at_least(high, required_high)
    raise ValueError(f"Unknown comparison: {op}")


def same_value(a, b):
    if isinstance(a, tuple) and isinstance(b, tuple):
        return all(same_value(x, y) for x, y in zip(a, b, strict=True))
    if isinstance(a, float) and isinstance(b, float):
        return isclose(a, b, rel_tol=1e-12, abs_tol=1e-12)
    return type(a) is type(b) and a == b


def evaluate(rule: Mapping, facts: Sequence[Mapping]) -> tuple[str, str]:
    if not facts:
        return "missing", "Falta evidencia vinculada a este requisito."
    accepted = {"offer"} if rule.get("scope") == "offer" else {"offer", "catalog"}
    comparable = [fact for fact in facts if fact.get("scope", "catalog") in accepted]
    if rule["op"] == "manual" or not comparable:
        return "review", "Verificar configuración, equivalencia de métricas o criterio compuesto."
    try:
        values = [normalized(f["value"], f["unit"], rule["unit"]) for f in comparable]
        if any(not same_value(value, values[0]) for value in values[1:]):
            return "review", "Valores incompatibles para la misma configuración."
        passes = match(rule, values[0])
    except (ValueError, TypeError, KeyError):
        return "review", "Unidad, valor o intervalo incompatible."
    if passes:
        return "pass", "El valor documentado satisface el criterio evaluado."
    return "fail", "El valor documentado queda fuera del criterio evaluado."


def eligibility(rows, *, complete):
    mandatory = [row["status"] for row in rows if row["mandatory"]]
    if "fail" in mandatory:
        return "ineligible"
    if complete and mandatory and all(status == "pass" for status in mandatory):
        return "eligible"
    return "pending"


def tco(upfront, recurring, years, rate):
    if type(years) is not int or not 1 <= years <= 40 or not 0 <= number(rate) <= 1:
        raise ValueError("Horizon must be 1–40 years and rate 0–100%")
    values = [number(x) for x in [*upfront, *recurring] if x is not None]
    if any(x < 0 for x in values):
        raise ValueError("Costs cannot be negative")
    annual_factor = sum((1 + rate) ** -year for year in range(1, years + 1))
    subtotal = sum(x for x in upfront if x is not None) + annual_factor * sum(
        x for x in recurring if x is not None
    )
    gaps = sum(x is None for x in [*upfront, *recurring])
    return {"subtotal": subtotal, "gaps": gaps, "total": None if gaps else subtotal}


def rank(alternatives, quality_weight):
    if not 0 <= number(quality_weight) <= 1:
        raise ValueError("Weight must be between 0 and 1")
    eligible = [item for item in alternatives if item["gate"] == "eligible"]
    if not eligible or any(item["cost"] is None or item["quality"] is None for item in eligible):
        return []
    if any(number(a["cost"]) < 0 or not 0 <= number(a["quality"]) <= 1 for a in eligible):
        raise ValueError("Invalid cost or quality score")
    cheapest = min(a["cost"] for a in eligible)
    highest = max(a["cost"] for a in eligible)
    span = highest - cheapest
    ranked = []
    for item in eligible:
        economic = (highest - item["cost"]) / span if span else 1.0
        score = quality_weight * item["quality"] + (1 - quality_weight) * economic
        ranked.append({**item, "score": score})
    return sorted(ranked, key=lambda item: (-item["score"], item["id"]))


def comparable_purchases(a, b):
    dimensions = ("category", "basis", "scope", "currency")
    return (
        a["id"] != b["id"] and all(a[k] and a[k] == b[k] for k in dimensions)
        and all(item.get("quantity", 0) and item["quantity"] > 0 for item in (a, b))
        and a["scope"] != "Alcance contractual sin conciliar"
    )
