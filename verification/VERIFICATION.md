# Phase 2 verification · 17 December 2026

The Phase 2 source was built from the Phase 1 package with SHA-256 `fb573bd6e267d7a6c44124fb51ec8622948f319e134933a523a589895118a986`. The beam, contact, equilibrium and section engines are unchanged. The CG and tube calculation equations are also unchanged. The [previous engineering checks](PHASE1.md) describe the assumptions and limits of those calculations.

## Workflow checks

All 311 Python tests and 37 subtests passed. The Chromium workflow and section editor checks also passed.

| Area | Checks performed |
| --- | --- |
| Projects | Create, download, upload, close, cancel closing, re-open, isolate sessions, reject invalid and duplicate records. |
| Calculation records | Save in place, Save As, rename, duplicate, confirm or cancel deletion, and open saved records without transferring inputs between calculators. |
| Drafts | Restore blank dimensions, non-sequential IDs, hidden load positions, mixed point and uniform forces, rod radius mode and unfinished section polylines. |
| Decimal fields | Enter signed fractions and decimals, normalize after Enter or blur, check bounds and invalid denominators, keep step buttons and reset invalid text. |
| Frame controls | Start new components at 0°, preserve existing rotations, keep frame save and upload functions, and independently edit duplicates at their initial coordinates. |
| File fidelity | A Chromium run imported a legacy frame with different mesh, bending, shear and weight-sharing settings from the initial editor. Every saved input matched the uploaded design. Frame results matched after downloading, refreshing and reopening the project. |
| Calculation accuracy | Repeated the nominal mechanics regression suite and the separate statics checks for 64 simply supported spans and 320 applied loads. |

An early browser check detected stale checkboxes after importing a design. The editor now explicitly initializes the new model controls. A browser regression exercises this path because the Python widget simulator alone did not expose the issue.

## Reproduction

Install the runtime dependencies as described in the [project guide](../README.md). The Python checks and independent span comparison run from the application folder.

```sh
python -m pip install pytest
python -m pytest -q
python verification/check_spans.py
```

The section editor checks use Node.js and jsdom.

```sh
npm --prefix tests install
npm --prefix tests test
```

The optional Chromium workflow check runs against a local instance launched with `python -m streamlit run app.py`. Run it from a second terminal in the same folder.

```sh
python -m pip install playwright
python -m playwright install chromium
python verification/check_browser.py
```

Node and Playwright are only needed for the corresponding developer checks. The runtime dependency list is unchanged. The test environment used Linux, Python 3.12.16, Streamlit 1.68.0 and Chromium. The Windows batch launcher was retained from Phase 1 and was not executed on Windows during these checks.

## Records

See python_checks.txt, browser_checks.txt, sketcher_checks.txt and span_checks.txt for Phase 2 runs. The files verification.json and formula_checks.txt preserve the Phase 1 example calculations and equation syntax checks. The four reference designs in tests/fixtures are for automated tests. The project and frame menus do not load these designs. The file source_manifest.json lists the SHA-256 of every distributed file except itself.

A saved calculation stores its editable inputs. The app recalculates results on opening, subject to complete inputs and model validation. A project file is neither a permanent calculation report nor an approval of its design. Retain the software revision and any required calculation records with the project.
