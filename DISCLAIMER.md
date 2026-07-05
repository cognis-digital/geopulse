# Disclaimer

geopulse is an **open situational-awareness / disaster-response / OSINT** tool.
It aggregates and reformats **public** data feeds for awareness and coordination.

## Scope

geopulse is strictly for **defensive situational awareness, disaster response,
and force protection**. It produces benign awareness/sensor/alert markers.

geopulse does **not** provide, and must **not** be used for:

- targeting, target designation, or fire-control;
- weapon guidance, cueing, or employment;
- any kill-chain function or offensive operation.

Cursor-on-Target output uses friendly/neutral awareness type codes only; hostile
or suspect affiliation atoms are never emitted. This is enforced by an automated
guardrail test.

## Data

- All data originate from third-party public providers under their own terms
  (see the source table in `README.md`). Attribute them when you publish derived
  products.
- geopulse links to and caches fetched data locally; it does **not** bundle or
  redistribute licensed datasets.
- Feeds may be delayed, incomplete, or unavailable. Do not rely on geopulse as a
  sole source for life-safety decisions. Verify against official sources.

## No warranty

Provided "as is", without warranty of any kind. See `LICENSE` (COCL-1.0).
