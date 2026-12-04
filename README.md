# v3.1.1 — tentative cassette mechanism graphic

This update adds a small **fun, clearly tentative cassette graphic** to the Mechanical repetition section when a non-standard RPM result is treated as possible cassette transport noise.

## What changed
- For **non-standard RPM** results that qualify as **possible cassette mechanism** evidence, the report now shows a small cassette illustration.
- **Roller-like** rates (for example roughly 60–110 RPM) highlight the **pinch-roller / capstan area** and show an approximate equivalent diameter.
- **Spool-like** rates (for example roughly 18–45 RPM) highlight the **reel / spool area** and show an approximate effective spool diameter.
- The wording is explicitly **tentative** and states that the graphic is a **fun visual aid only**.
- For spool-like rates, the report now states that **tape position cannot be determined reliably from a single RPM reading**.

## Notes
- This is a **presentation-layer feature** only. It does **not** change the underlying scoring or origin logic.
- Saved/public report compatibility is preserved because the illustration uses the existing safe HTML/CSS reporting path.

# v3.1.2
Main RPM card now shows the tentative cassette diagram, scaled candidate tape-pack diameter, roller/capstan highlight, and available drift, pitch and treble-loss evidence. No scoring change.

# v3.1.3
Concise actual-figure diameter calculation beneath the cassette diagram; verified public report serialization. No scoring changes.

# v3.1.4
Cassette diagrams now use embedded PNG images in live and shared reports, avoiding reliance on SVG rendering. Publish a new report after updating. No scoring changes.
