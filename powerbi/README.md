# Power BI Desktop

Open **MedTech.pbip** with Power BI Desktop. The project embeds the reviewed CSV snapshots in Power Query M, so it can be moved to another computer. Run `python -m medtech.powerbi` from the repository root to regenerate the snapshots and PBIR pages. Refresh the model after opening and save a PBIX from Desktop using Save As when a binary deliverable is needed.

The compliance fact has one row per equipment and reviewed requirement. Study filters Requirement, which filters Assessment. Equipment filters Assessment and Economics. Buyer and Supplier filter Purchase. The economics table explicitly retains missing TCO. The historical value measure exposes an individual amount at one observation only. Report pages cover compliance, costs and purchases.

In DAX Query View after refresh, run:

```dax
EVALUATE
SUMMARIZECOLUMNS(
    Study[Caso], Equipment[Equipo],
    "Evaluaciones", [Evaluaciones],
    "Cumple", [Cumple],
    "No cumple", [No cumple],
    "Sin evidencia", [Sin evidencia],
    "Revisión técnica", [Revisión técnica]
)
EVALUATE ROW("Compras", [Observaciones])
```

Compare the four case/equipment rows with `build/portfolio.json`. Expect 94 evaluations and 5 historical observations in total.
