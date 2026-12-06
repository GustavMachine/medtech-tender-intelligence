"""Reconcile high-value textual fields from staged PDFs against reviewed facts."""
import argparse
import json
import re
from decimal import Decimal
from pathlib import Path

from medtech.build import load_catalog

AWARD_LINE = re.compile(
    r"\s+(?P<item>[1-5])\s+(?P<currency>SOLES|DOLARES)\s+(?:S/\.|USD)\s*"
    r"(?P<amount>[\d,]+\.\d{2})\s+Adjudicado\s*$",
    re.MULTILINE | re.IGNORECASE,
)
DISPLAY = re.compile(r"(?P<inches>\d+(?:\.\d+)?)\s+inch(?:\s*\((?P<option>Option)\))?\s*$",
                     re.IGNORECASE | re.MULTILINE)


def active_page(source, page):
    matches = [row["text"] for row in source["pages"] if row["page"] == page]
    if len(matches) != 1 or not matches[0]:
        raise ValueError(f"Page {page} is missing or requires manual review")
    return matches[0]


def parse_award(text):
    observations = {}
    for match in AWARD_LINE.finditer(text):
        item = int(match["item"])
        if item in observations:
            raise ValueError(f"Repeated award item {item}")
        observations[item] = (
            "PEN" if match["currency"].upper() == "SOLES" else "USD",
            Decimal(match["amount"].replace(",", "")),
        )
    return observations


def parse_screens(text):
    return {(float(match["inches"]), bool(match["option"])) for match in DISPLAY.finditer(text)}


def reconcile(directory):
    catalog = load_catalog()
    reference = {s["id"]: s for s in catalog["sources"]}
    staged = {}
    for identifier in ("award", "v7"):
        entry = json.loads((directory / f"{identifier}.json").read_text(encoding="utf-8"))
        if entry["sha256"] != reference[identifier]["sha256"]:
            raise ValueError(f"Unreviewed source version: {identifier}")
        staged[identifier] = entry
    award = next(row for row in catalog["purchases"] if row["id"] == "pmesut-5")
    amounts = parse_award(active_page(staged["award"], award["page"]))
    if set(amounts) != {1, 2, 3, 4, 5} or amounts[5] != (award["currency"], Decimal(str(award["amount"]))):
        raise ValueError("The extracted award table does not match the reviewed lot amount")
    facts = [f for f in catalog["facts"] if f["source"] == "v7" and f["feature"] in {"monitor", "secondary"}]
    displays = {(f["value"], f["scope"] == "optional") for f in facts}
    if not displays <= parse_screens(active_page(staged["v7"], 9)):
        raise ValueError("Samsung screen values differ from the reviewed evidence")
    return {
        "award": {"item": 5, "page": award["page"], "amount": str(amounts[5][1]), "currency": amounts[5][0]},
        "screen_facts_matched": len(displays),
        "manual_checks": ["Award supplier for merged cells", "Tender scan transcription", "Display role labels"],
    }


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--directory", type=Path, default=Path(".cache/raw"))
    print(json.dumps(reconcile(parser.parse_args().directory), ensure_ascii=False, indent=2))
