# MedTech Tender Intelligence

An auditable engineering portfolio project for technical screening and lifecycle costing of public ultrasound procurement in Peru.

[Open the public dashboard](https://gustavmachine.github.io/medtech-tender-intelligence/) · [Source audit and design](docs/decisions.md) · [Data model and methods](docs/data-model.md) · [User manual](docs/manual.md) · [Validation](docs/validation.md)

## What the data shows

Peru's UE118 awarded lot 5 of LPI 005-2025-PMESUT, an ultrasound package for UNMSM, to Sievert Perú E.I.R.L. for **PEN 560,000** on 23 March 2026. The documented lot includes auxiliary equipment and services. The primary comparison checks 34 normalized criteria against two manufacturer catalogs. Both catalogs document the two required screen diagonals. Both remain pending because public product documents cannot establish the full offered configuration and services. A secondary EsSalud case contains 13 selected criteria, including explicitly optional criteria and a single-endpoint tolerance for probe ranges. [Tender index](https://www.ue118.gob.pe/proveedores/lpi-n%C2%B0-005-2025-pmesut) · [EsSalud specification](https://ietsi.essalud.gob.pe/wp-content/uploads/2025/09/EB-074-1.pdf)

| Baseline | Evaluations | Favorable checks | Insufficient information | Requires review | Adverse checks |
| --- | ---: | ---: | ---: | ---: | ---: |
| PMESUT · Samsung V7 | 34 | 2 | 28 | 4 | 0 |
| PMESUT · Mindray DC-70 X-Insight | 34 | 2 | 30 | 2 | 0 |
| IETSI · Samsung V7 | 13 | 3 | 8 | 2 | 0 |
| IETSI · Mindray DC-70 X-Insight | 13 | 2 | 9 | 2 | 0 |

Five historical observations illustrate how award, reference, audit and contract amounts vary. The sample has zero matched pairs for unit-price comparison. Both equipment TCO estimates and the multicriteria ranking are pending verified configuration-specific inputs. The simulator accepts labeled assumptions for scenario analysis.

## Deliverables

- [Excel with PivotTable and two TCO scenarios](docs/deliverables/evaluacion.xlsx)
- [Editable technical-commercial proposal](docs/deliverables/propuesta.docx) and [PDF](docs/deliverables/propuesta.pdf)
- [Executive presentation](docs/deliverables/resumen.pptx)
- [Power BI project](powerbi/MedTech.pbip) and [refresh and reconciliation instructions](powerbi/README.md)

## Reproduce

Run from the repository root with Python 3.11+ and Node 22+ for the dashboard test.

```sh
python -m medtech.build
python -m medtech.powerbi
python -m http.server 8000 --directory docs
```

Open `http://localhost:8000`. The dashboard also works by opening `docs/index.html` as a local file. The build writes a SQLite database, CSV tables and a JSON audit snapshot to `build/`. The checked-in Pages payload is written to `docs/data/portfolio.js`.

```sh
python -m pip install pytest
python -m pytest -q
```

### Sources and Office

```sh
python -m pip install -r requirements-artifacts.txt
python -m medtech.acquire award
python -m medtech.acquire eett
python -m medtech.acquire v7
python -m medtech.audit
python -m medtech.proposal
```

The download command accepts `--local PATH` to verify a copy obtained directly from the publisher. PDF extraction uses Poppler or pypdf. Scanned pages are flagged for review. The normalized records in `data/catalog.json` are reviewed inputs, with scope, physical page, publisher URL and hash where bytes were available. The workbook is generated with the bundled `@oai/artifact-tool`; set `MEDTECH_NODE_MODULES` to that runtime's `node_modules` path and run `node scripts/workbook.mjs` after building. On Windows with Office, run `pwsh -File scripts/office-verify.ps1` to recalculate and add the native Excel PivotTable.

## Architecture and interpretation

The Python engine supports scalar comparisons, bounded values, inclusive interval coverage, unit normalization and conflicting observations. SQLite records the requirement-to-evidence relationship. Python's audited results feed the web, Excel, Power BI and proposal. The commercial gate uses mandatory checks independently of any economic score. Conditional catalog options, transducer bandwidth and bundled offer evidence require review where the metrics or commercial scope differ.

Commercial and technical demonstration for a historical case. Manufacturer names identify cited products. Consult the [audit and limitations](docs/decisions.md) for evidence boundaries and sample selection.
