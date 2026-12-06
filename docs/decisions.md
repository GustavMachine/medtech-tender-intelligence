# Scope, acceptance and technical decisions

## F00
The primary purchase is LPI 005-2025-PMESUT, lot 5 (BIO-036), a one-unit ultrasound lot with academic equipment, accessories and services. The inventory in data/catalog.json records direct publisher URLs, dates where identifiable, and hashes for locally obtained documents. Source PDFs are linked and downloaded on demand. Public accessibility alone does not establish redistribution rights. Only normalized facts and short paraphrases are published. No patient data or vendor offers are held.

The amended PDF and amendment schedule were inspected visually. The award notice was read as a text table and matched to bidding document Section VII, list of goods, lot 5. That linkage establishes a historical lot amount. It provides neither a price for a catalog model nor a price stripped of bundled services and peripherals. The EsSalud IETSI 2025 sheet is an additional technical reference for tolerance and optional criteria. The historical EsSalud 2019 tender and Ica control finding provide context. The procurement sample is purposive and supports neither representative trends nor supplier market shares.

## Design
Reviewed document facts feed Python, SQLite and a generated static dataset. Python owns the compliance rules. A static browser interface works on Pages with relative paths and can use the same deterministic fixtures for parity. CSV exports are the interface for Excel and the Power BI star model. Human review is required for scanned PDFs and conditions where a catalog cannot establish offer scope. No AI extraction or backend service is required. Office libraries produce editable outputs and a reproducible report. Direct GitHub Pages fits the requested distribution.

- F01 accepts reproducible downloads, page-bound evidence, explicit scanned-page handling and relational validation.
- F02 accepts four statuses, numeric and range rules, explicit handling of conflicting evidence, and an independent mandatory gate. Full award eligibility is outside the scope of a partial documentary screen.
- F03 accepts a finite-horizon TCO with blank-aware inputs and explicit input basis. Rankings require complete eligible alternatives and comparable costs.
- F04 accepts an inspectable historical sample with original currency, amount basis and source. Unit-price comparisons require matching category, scope, amount basis and currency.
- F05–F08 accept editable Office proposals, static dashboard, Excel and Power BI outputs with reconciliation, integration tests and verified deployment where the environment provides access.

## Extension decisions
The same PMESUT file index has amended requirements for mobile radiography. The HNDAC control report provides a separate CT contract and X-ray contract. FDA documentation covers each modality, including MRI. A cross-modality database needs subtype-specific features and matched product documents and purchase scopes. This release focuses comparisons on ultrasound. No MRI purchase panel was validated.
