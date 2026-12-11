# Threat-Level-Midnight Range

About 100 modules (1 to 1.5 hours each) that pair a red team objective with a threat hunt in a UDM-based SIEM.

## Layout
- `modules/` content, one JSON file per tier (`tiers.json` lists the tiers)
- `modules/guides/` full step-by-step guides, one `<MODULE_ID>.json` per module (validated by `tools/ad_range/guides.py`)
- `src/page/template.html` the tracker page; content is injected as JSON at build time
- `tools/ad_range/` Python validator (pydantic) and build script
- `tests/` pytest + hypothesis unit and fuzz tests
- `qa/` ESLint security config and the jsdom + fast-check page tests
- `dist/index.html` the built page

## Setup (once)
    python -m pip install -e ".[dev]"
    npm ci

## Every change
    python tools/qa.py

Nothing is committed to Git unless this prints `GATE PASSED`.

## Content rules
- Red objectives stay short (max 280 characters): the objective and the Atomic Red Team test or ATT&CK ID, not a how-to.
- UDM fields must be on the allowlist in `tools/ad_range/udm_fields.py`. Your own SIEM's parsers may map some sources differently; Foundations modules check this.
