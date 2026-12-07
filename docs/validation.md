# Validation and extraction review

## Manual source checks

| Document | Location | Check |
| --- | --- | --- |
| UE118 amended BIO-036 | PDF p. 1, A02–A07 | Visual review of both display thresholds, scan depth, processing channels and the probe bands. A06 follows the amendment, not the original. |
| UE118 amended BIO-036 | PDF p. 2, section B | Visual review of quantity 1, warranty 24 months, delivery 75 calendar days, manufacturing year 2024 onwards, installation and training. |
| UE118 amendment schedule | PDF pp. 1–3 | Visually matched A02, A03, A05, A06 and A07 with the revised specification. |
| UE118 bidding document | Section VII, list of goods | DOCX table confirms lot 5 and quantity 1 are the 4D color Doppler ultrasound. |
| UE118 award | PDF p. 1, item 5 | Text-table review ties PEN 560,000 to Sievert Perú E.I.R.L. using the item number. |
| Samsung V7 brochure | PDF pp. 5, 8–11 | Main 21.5 in, secondary 14 in, 23.8 in as optional, export to USB, catalog probe references. Option and model identifiers are separated from firm specifications. |
| Mindray Rev A brochure | PDF p. 3 | Checked 21.5-inch monitor and 13.3-inch touchscreen. The wording “HD” is insufficient to resolve the IETSI Full HD gate for this variant. |
| Mindray transducer sheet | PDF p. 1 | C5-1E and C11-3E values are published as bandwidth. Procurement frequency and transducer inclusion require additional documentary support. |
| IETSI EB-074 | PDF pp. 1–2 | Verified limits, optional rows and tolerance at one endpoint only. |

Local SHA-256 values were checked for the main tender, award and Samsung PDF. The IETSI requirement sheet was reviewed against public page text. The Mindray public PDF pages were accessible via source indexing, while direct automated downloads received 403 responses in the authoring environment. The catalog retains page links and leaves local hashes empty for these two documents.

The staged award table and Samsung dimensions also reconcile via deterministic layout parsers. The award parser checks all five unique item positions and the amount and currency for lot 5. A reviewer confirms the supplier in the merged cell, the lot mapping and the designations of the three published diagonals.

## Engineering acceptance

- Unit tests exercise numerical units and constraints, evidence conflicts, partial vs missing evidence, optional vs mandatory requirements, and blank-aware economic calculations.
- Integration tests check observed results from the audited case, relational integrity and generated outputs.
- The build reconciles the SQLite view against Python for every case, model and status.
- The Excel workbook recalculates both cases using COUNTIFS and checks every status against Python. Native Excel tests switch cases and confirm a two-stage discounted TCO with both blank and explicit zero values. The workbook contains a native PivotTable.
- Power BI Desktop refreshed the embedded Power Query sources and executed DAX against the running model. All four case/model rows match Python, SQL and Excel. Separate DAX returned five purchases, zero eligible alternatives, PEN 560,000 for the PMESUT lot, and a blank TCO for V7.
- The web acceptance script checks local or deployed views by opening the case, applying filters, checking evidence links, exercising TCO and downloading the CSV. Word, PowerPoint and PDF were rendered and inspected in the authoring environment.
- The first public release was verified in a fresh browser context. Matrix filters, evidence links, CSV export, TCO, responsive width and Office downloads passed on the anonymous HTTPS URL.
