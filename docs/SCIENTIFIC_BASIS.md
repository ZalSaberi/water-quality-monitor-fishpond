# Scientific Basis — Water Quality RFP 6172

## Runtime scope

The current prototype evaluates warm-water fishpond samples with four RFP core variables:

- Temperature (°C)
- pH
- Dissolved Oxygen (mg/L)
- Electrical Conductivity (µS/cm)

## WarmWater_RFP profile

| Parameter | Preferred | Suitable | Runtime behavior outside suitable |
|---|---:|---:|---|
| Temperature | 20–28 °C | 16–30 °C | Alert |
| pH | 6.5–8.5 | 6.5–9.5 | Alert |
| DO | 5–9 mg/L | 2–9 mg/L | Below 2 = Alert; above 9 = Review operationally, Non-compliant strictly |
| EC | <3000 µS/cm | <8000 µS/cm | Alert at >=8000 |

The suitable ranges are taken from the uploaded INSO 8726 table. The 5 mg/L operational preferred lower bound for DO is supported by the Iranian fishpond study included with the project.

## Why compliance and operational status are separate

`INSO Compliance` answers a strict table-range question. `Operational Status` is a UI severity designed for a simple prototype. In particular, DO above the listed 9 mg/L range is not treated as an automatic danger condition by itself; it produces Review while remaining Non-compliant with the strict range.

## Source label policy

The original fishpond dataset class (`Normal/Caution/Warning/Severe`) is preserved only as `source_class`. It is not used by the application rule engine. The Python engine recomputes all RFP statuses from the four monitored variables.

## Revision caveat

The uploaded INSO 8726 file is the first edition. Before production or regulatory use, the current official revision must be verified from the Iranian National Standards Organization.
