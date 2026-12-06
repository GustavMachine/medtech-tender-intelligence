from decimal import Decimal

import pytest

from medtech.audit import active_page, parse_award, parse_screens


def test_parse_layout_cells_and_options():
    award = "          5       SOLES       S/.   560,000.00    Adjudicado\n"
    assert parse_award(award) == {5: ("PEN", Decimal(560000))}
    with pytest.raises(ValueError, match="Repeated"):
        parse_award(award + award)
    assert parse_screens("control       14 inch\n           23.8 inch (Option)\n") == {
        (14.0, False), (23.8, True)
    }


def test_scan_routed_to_manual_review():
    with pytest.raises(ValueError, match="manual review"):
        active_page({"pages": [{"page": 1, "text": ""}]}, 1)
