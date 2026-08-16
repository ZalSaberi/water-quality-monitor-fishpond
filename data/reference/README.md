# Scientific and data reference

`6172_Water_Quality_Master_Dataset.xlsx` is the project master workbook used to derive the runtime fixtures. Runtime code does **not** depend on opening this Excel file; the bundled CSV fixtures are deterministic and versionable.

Primary scientific basis used by the current runtime:

1. Iranian National Standard 8726 — pond water for common warm/cold water fish (uploaded first-edition copy).
2. Iranian warm-water fishpond study (Rasht/Gilan) for local validation and the operational preferred DO lower bound.
3. Freshwater Fishpond Multisensor dataset (Zenodo 19210095) for the real multisensor sample data.

Iran river and groundwater datasets remain research/auxiliary references and are intentionally not loaded into the v0.2 runtime because they do not contain all four RFP core measurements (Temperature, pH, DO, EC).
