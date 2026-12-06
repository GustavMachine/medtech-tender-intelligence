# Data and methods

| Record | Grain | Keys and lineage |
| --- | --- | --- |
| Source | One document or official site | Publisher, URL, date or edition, SHA-256 and PDF page count when verified |
| Study | One procurement or institutional reference | Source ID and a coverage flag |
| Equipment | One documented catalog model | Manufacturer, source and configuration notes |
| Requirement | One operational control from one study | Study ID and clause ID, physical PDF page, value, unit, operator, obligation and evidence scope |
| Evidence | One observation linked to one model and feature | Source and page, original normalized value, applicable scope and reviewer note |
| Assessment | One model × requirement | Four-state decision, reason and evidence bridge |
| Purchase | One identified public monetary observation | Buyer, supplier when known, amount, currency, amount basis, package scope, quantity and source |

## Decision rules

Numeric conversion supports length, frequency and decimal storage. Comparisons are inclusive, with a numerical tolerance for floating point representation only. The IETSI probe frequencies accept coverage of the requested interval, or a shortfall of at most 1 MHz at one end where the other end fully covers its bound. This tolerance is reference-specific. A manufacturer bandwidth value is a different metric unless justified evidence establishes equivalence. A conditional option cannot prove the configuration offered. Catalog facts can establish individual catalog-level criteria. Offer-level controls require offer-level evidence. “Store” and “Storage” are treated as textual aliases in a matched service context, without inferring DICOM license activation, service role, version or conformance.

Mandatory failures take priority for technical ineligibility. Acceptance requires complete coverage and passing evidence for every mandatory requirement. The public cases are partial documentary screens, so missing or reviewed criteria cannot yield eligibility. Desired criteria are excluded from the gate.

## Economic calculation

For a horizon of N years and discount rate r, TCO equals purchase, installation and training at year zero plus the sum of each annual maintenance, operation and consumables cost divided by (1+r)^t. A blank fiscal input withholds the complete TCO. A known subtotal is available for troubleshooting the budget. An explicit zero is a usable input. The simulator uses constant annual costs in PEN. Residual value and disposal are outside the sample because no verified inputs are available. [WHO offer evaluation](https://www.who.int/about/accountability/procurement/principles-and-processes) · [European Commission lifecycle costing](https://green-forum.ec.europa.eu/green-business/green-public-procurement/life-cycle-costing_en)

The ranking function expects eligible alternatives already aligned to a shared cost scope and an explicitly defined desired-criteria score in [0,1]. It normalizes cost over the eligible cohort and applies the same weight per alternative. Weights are swept in 25-point increments. The supplied cases have zero eligible alternatives. Any price comparison requires matched amount basis, currency, quantity and commercial scope. The public sample is curated for traceability, with the Ica year referring to the audit, so it cannot estimate annual volumes or represent the national market.
