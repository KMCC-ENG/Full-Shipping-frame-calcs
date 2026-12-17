# Engineering Calculators · Phase 1 verification

17 December 2026 · Based on the supplied suite matching source e3c4a9b. The results here cover software checks and controlled mechanical examples. Actual lifting capacity requires separate engineering assessment.

This is the historical Phase 1 record. The current test log and source manifest are for Phase 2. The four reference layouts are now in tests/fixtures.

## What changed

| Review finding | Corrective action | Observed result |
| --- | --- | --- |
| F1 · Missing force | Keep interval endpoints, verify the length loaded, independently sum factored forces and first moments, and check reactions. | All 1,000 lbf present at 24, 48, 72, 144 and 288 divisions with shear on and off. Reactions 481.25 and 518.75 lbf. Peak stress 7,905.3 psi. Corrupting a force or a nodal couple stops calculation. |
| F2 · Missed peak | Retain one-sided limits, solve stationary points on constant sections and search within changing sections. Refine deep cuts. | 44.494 ksi at 72 and 144 divisions. The deeper cut gives 44.865 ksi at 8 and 16. Both exceed 44 ksi. |
| F3–F5 · Interference and disconnected load paths | Check the uncut material, longitudinal joins, welded pad attachment, competing seats, coil collision, unsupported rigid motion and gross movements. | Uncut overlap, separated layers joined through air, ambiguous bearings, stacked contact and an unsupported centre tie stop the calculation. A properly supported two-tie test returns 750 and 250 lbf. |
| F6 · Fillet removes a curve | Preserve unrelated curved edges. Stop unsupported fillets beside arcs before changing the sketch. | The retained notch gives 45.299 ksi at 128 segments, compared with 45.354 ksi for exact arcs. Old sketches require inspection if an arc was deleted. |
| F7 · Display width carries load | Require physical outlines for direct bearing. | A schematic manual width cannot create a beam-to-beam contact force. |
| F8 · Bar rotation and stress envelope | Use the rotated bar height for automatic placement. Identify manual coupled stresses as rectangular bounds. | Corrected area 3.234375 in² and stress 5.406 ksi. Draw the real cross-section where empty corners matter. |
| Solver and refinement | Solve beam forces and movements together. Reject invalid force, gap and compatibility residuals. Include reactions, bearings, peak locations and movements in the mesh comparison. | The angle with a point load at 24.001 in solves at 71, 72 and 73 divisions. For two beams in continuous bearing, 1,000 lbf and 24,000 lbf·in transfer across the interface. |
| Worksheet and inputs | Keep both shear limits at jumps, preserve opposing loads in free-body diagrams, correct the lateral datum, detach old assignments on Design reset, and reject invalid imported settings. | The centre-load worksheet shows +500 and −500 lbf. Opposing distributed loads retain the 3,600 lbf·in couple. Invalid imported data leave the open design unchanged. |
| T1–T4 · Tube calculation | Use high-precision clamp equations and interval-local polynomials. Preserve small printed coefficients. Withhold results and CSV when numerical checks fail. | Coincident support/load case gives zero spurious shear. The extreme spacing example returns 100 and 0 lbf. The small quartic term remains in the worksheet. |
| CG · Display and endpoints | Group coincident point markers, retain individual records, use consistent endpoint arithmetic. | Two 35 lbf points display as 70 lbf at their shared location. A part exactly at the end is identified at the end. |

## Independent comparisons

- 64 simply supported spans with 320 signed input entries, each acting downward. The reference uses static equilibrium and bisection of the shear diagram. Maximum absolute errors were below 1.1 × 10⁻¹¹ lbf·in in bending moment and 7.3 × 10⁻¹² psi in stress.
- 500 cut-section comparisons with independent rectangle sums. The largest error divided by max(1, absolute reference) was below 1.5 × 10⁻¹⁴. Five independent integrations also reproduced the chosen shear-area approximation. Its physical accuracy depends on the section.
- 120 mixed tube cases with 5,590 comparison stations. Maximum absolute peak-stress difference below 4.4 × 10⁻¹¹ psi.
- 10,000 longitudinal balance cases. The 9,773 defined values agreed with independent first moments within 2.3 × 10⁻¹³ in. All 227 zero-weight cases returned an undefined CG.
- The four original examples at 32 divisions in both planar and free coupled modes produced 4,541 matching chart/export rows and 928 matching force/export rows. All 20 member worksheet shear checks agreed with the corresponding right-hand force sum within 0.005 lbf. These are reporting consistency checks.
- The 222 worksheet formulas from the planar and free coupled four-layer examples parsed in KaTeX. Parsing checks syntax only.

## Bundled examples

The examples retain their original inputs. These are computed demands in illustrative models, including an example above the material yield input.

| Model | Peak at 72 (ksi) | Peak at 144 (ksi) | Max absolute vertical movement at 144 (in) | Max rod tension at 144 (lbf) |
| --- | ---: | ---: | ---: | ---: |
| Two-layer | 25.78003 | 25.78002 | 0.054333 | 351.07 |
| Four-layer | 121.06299 | 121.06301 | 0.136801 | 1,992.61 |
| With blocks | 36.25837 | 36.25836 | 0.059505 | 999.65 |
| Partial-length weld | 2.43148 | 2.43148 | 0.007555 | 52.45 |

Check individual members and bearing forces. A stable overall maximum can hide differences in other members. For example, B3 in the four-layer example changes from 7.943 to 7.961 ksi. Changing mesh density also changes the integration of self-weight and the contact stations.

## Repeating the checks

With the application dependencies installed, run these commands from the folder containing app.py. The last two commands require Node.js for the sketcher checks. Node.js is optional for app use.

```sh
python -m pip install pytest
python -m pytest -q
python verification/check_spans.py
npm --prefix tests install
npm --prefix tests test
```

The Phase 1 Python run passed 204 tests and 37 subtests. The sketcher checks also passed. The additional independent comparisons listed above were performed separately. See verification.json for the eight bundled-example runs and package versions. The SHA-256 manifest covers all distributed files except the manifest itself.

## Interpretation

The frame analysis assumes small, elastic movement, rigid coil spacers, frictionless vertical contact and tension-only rods without preload. Check actual seating, support layout, connection stiffness and dimensions independently. The member screen at 10% of length, coil screen at 10% of span and rotation screen at 0.1 rad detect gross violations only. No allowable displacements are derived from them. Compare multiple mesh and curve settings, especially where the section changes abruptly. Verify fabrication and lifting checks separately, including welds, holes, local stress concentrations, stability, torsion, rigging, dynamic effects and any inelastic response.
