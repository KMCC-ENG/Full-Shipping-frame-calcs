# Shipping Frame Load Analyzer

## Project and inputs

Open a project and select the Shipping Frame Load Analyzer card for a new frame. Open an existing calculation from its name under the card. A saved frame recalculates on opening if its inputs are complete. After edits, use **Calculate / refresh results**. Return Home and download the project to keep the updated file. See the [project guide](../README.md) for saving and reopening.

Each coil and rod has a **Duplicate** button. The copy has a unique ID and name. All other model inputs, including its coordinates, are copied. Edit the new position before analysis. Check the weight shares and bearing faces after adding a coil.

## Enter a frame

1. In **Design**, click **Add beam layer** to add one layer at a time. There is no fixed layer-count limit. A fully welded built-up section counts as one layer.
2. Expand each beam's row, then set its longitudinal start, length and vertical datum. Choose an angle, HSS, C-channel, a listed welded combination, a section with a flat bar, **Custom draw**, or **Custom properties**. Expanding/editing a beam or clicking **Inspect this beam** selects its cross-section view; the **Inspect beam** controls can also switch the view.
3. For welded combinations, set the component dimensions, orientation and offsets. Components can cover different portions of the beam length. Full composite action is assumed where the components overlap; weld capacity is not calculated.
4. Add lifting holes and rectangular blocks under the design inputs for their parent beam.
5. Add coils by centre x, centre y and outside radius. Intersecting coil cylinders automatically remove main-member material. You do not enter separate cutout radii or positions. Check the nearest eligible face on each side. A selected face cannot bypass a nearer one. Equally close seats on multiple beams require a separate load-sharing model.
6. Add rods by position, diameter/radius, thread pitch, welded beam and the beam with the nut on top. The schematic shows the weld in red and the nut/washer in gold. Override estimated attachment elevations and effective free lengths when needed.
7. In **Loading**, enter the total coil-package weight and how it is shared between longitudinal shipping frames. Enter relative coil weight shares if the coils have different weights. Beam/block/rod self-weight can be included automatically.
8. Review **Material**, then inspect the result tabs. The default load multiplier is 1.0 for static gravity; any project lifting multiplier must be supplied by the user.

The default design has **0 beams, coils, rods, lifting points, blocks or additional loads**. New beam, coil and rod geometry fields start blank. Select the section, enter its dimensions and positions, and choose the rod attachments before calculating. Zero is a valid coordinate. Draft JSON files can retain blank inputs for later completion. New sections start at 0° rotation. Change the rotation as needed. The schematic and remaining-section view update while you edit. Press **Calculate results** (or the sidebar's **Calculate / refresh results**) to run the full analysis. After a design, loading or material change, the old results are hidden until you calculate again. Switching views and changing the inspection station reuse the current solution.

Each beam row has a **Remove layer** button. Removing a layer also removes rods connected to it, its lifting points, blocks and additional loads. Coil bearing selections referencing it return to Auto; the coils and other layers are retained. Every layer can be removed to return to an empty design. A newly added layer opens for editing and becomes the inspected beam. Saved models can contain more than five layers.

Identical immutable material sections share a bounded property cache, including their shear properties. This avoids repeating polygon integrations at every station when the section is unchanged. Exact geometry is the cache key; section properties and the mechanical equations are unchanged. On Streamlit versions with stateful tabs, only the selected result tab is rendered, so hidden graphs and calculation worksheets do not add work to each refresh.

A colored dashed line on the frame marks the selected section's **X position**. The X/Y rulers use the common frame datum. A beam keeps its color in the schematic, section preview, sketcher and calculation-page section drawings. Additional point loads and distributed loads appear on their assigned beams, including direction and factored magnitude; uniform loads also show intensity.

Inch-based dimension buttons change values by **0.5 in**. Typing 3/8 displays 0.375 after pressing Enter or leaving the field. The same fraction syntax applies to the section sketcher. Counts, angles, material properties and loads retain their own unit-appropriate steps.

**Reset Design**, **Reset Loading** and **Reset Material** affect only their own tab. Design reset restores an empty design and removes the designed coils/rods/holes/blocks, while retaining loading and materials. Saved beam loads and lateral restraints become unassigned. Select the replacement beam for each retained entry before using it again. Loading reset clears additional loads, restores loading defaults and resets coil weight shares, while retaining geometry/materials. Material reset restores the default steels and clears optional stress allowables. Analysis reset restores analysis settings and clears lateral constraints. If retained loads reference beams removed by a design reset, reassign those loads in Loading; they are not silently moved to another beam.

## Cross sections and section drawing

Preset dimensions are idealized **outside height, outside width and uniform thickness**, with sharp corners. They are not a database of certified rolled-section properties. Use actual wall thickness and dimensions; use Custom draw or manual properties when rolled radii or other details materially affect the result.

The section plane has horizontal **z** and vertical **y**. The app's `I`/`Ixx` is the second moment about the horizontal centroidal bending axis, `integral((y-ybar)^2 dA)`. Confirm your CAD axis before entering a manual Ixx.

Select **Custom draw**, then click **Open section sketcher**. A new section starts with a **blank canvas**. Click **Close sketcher** when finished; the drawing remains in your current design and reappears when reopened. Save the design JSON to keep completed outlines between browser sessions. The sketcher's input fields stay light with dark text in either app theme.

When drawing a polyline, click its starting point and move the cursor: a live length appears next to the segment. Click that dimension, or press **Tab**, enter a length in inches and press **Enter** to place the endpoint. The start point and current direction are retained. Select a finished shape and click its size labels to edit line lengths, rectangle width/height or circle/arc radius. Changing a polygon edge moves its endpoint, which also changes the adjoining edge; this is a simple geometric editor, not a solver that locks all existing dimensions. Close an outline before calculating section properties.

**Custom draw** provides rectangles, circles, closed polylines, arcs, fillets, curved polygon edges, numerical dimensions/coordinates, snap, ortho, pan/zoom, move, copy, rotate, mirror, delete and undo/redo. Add/subtract material operations run in drawing order. Open polylines remain construction until you close them. Numeric rectangle coordinates locate its lower-left corner; circle/arc coordinates locate its centre. Select a shape to edit its exact values. Corner/edge numbers start at 1. The outline is normalized to its lower-left local datum before the beam's position and component offsets are applied.

Curves are polygonized using the selected circle resolution. A closed outline is required to calculate section area and inertia. Invalid self-crossing regions are rejected. Built-up sections must be physically connected to develop the assumed composite action.

**Custom properties** accepts A, I, neutral-axis-to-top/bottom distances and effective shear area As. Ixx alone is insufficient for stress, shear flexibility and self-weight. This option has no geometric outline, so it cannot generate coil-seat removals or accept blocks. Use Custom draw for those members. Manual properties represent one uniform section for the full member length. For direct beam-to-beam bearing use a physical section outline. An entered display width cannot establish a bearing face. The solver rejects contact or potential closure of a manual section against another member when the outline is unknown.

## Blocks, rods and lifting holes

- A **rectangular block** belongs to its welded parent beam; it is not an extra layer. Enter its longitudinal centre, bottom elevation, length along the beam, vertical height, depth and depth centre. It must touch its parent and be tangent to the coil. Its material, weight, local section contribution and coil contact are included. It stays rectangular rather than being automatically cut by the coil. Presence of a block does not guarantee a positive contact force during lifting.
- Rods are **hand-tight, with zero preload and tension only**. Their stiffness uses E times the tensile stress area divided by effective free length. A rod passing through an intermediate beam is not automatically tied to that beam. The entered welded end and top nut seat define its force path. Nut, washer and weld-metal weights are excluded; rod weight uses its nominal cylindrical envelope and is lumped at its welded beam.
- Lifting forces are assigned directly to the selected beam at each entered x. Hole diameter/elevation are shown on the schematic. Separate lifting plates, hole material removal, pin bearing and tear-out are outside this model.

Default frame steel is **CSA G40.21 44W** (E 29,000,000 psi, nu 0.30, weight density 0.2836 lbf/in³, Fy 44,000 psi, Fu 64,000 psi). Default rods are **ASTM A193 B7** (same E/nu/density, Fy 105,000 psi, Fu 125,000 psi through 2.5 in diameter). All values are editable. The 44W default yield applies through 2.5 in thickness. Supplied B7 strength does not establish the strength of its welded attachment or heat-affected region.

## Analysis settings and lateral bending

Analysis settings have their own **Analysis** input tab. **Optional nominal-stress comparison** is in **Material**. **Additional beam loads** is displayed directly in **Loading**. The load-multiplier guide explains its effect on coil loads, additional loads and enabled self-weight.

**Include coupled vertical and lateral bending** is off for the original planar model and older saved designs. Checking it shows **Free to bend sideways**. With that second checkbox checked, both bending directions use the full centroidal inertia matrix, including Iyz. Unloaded lateral rigid-body movement is removed using zero-reaction reference conditions. Lateral deflections are reported relative to each member's end-to-end reference chord.

Uncheck **Free to bend sideways** to enter lateral constraints. Each constraint specifies a beam, frame X coordinate and a fixed-zero lateral displacement, lateral bending rotation, or both. At least one completed constraint is required in this mode. The lateral rotation is the slope of lateral bending. A constraint at one station can remove only a rigid-body mode, so the actual number and positions of physical restraints affect the bending response.

Bearing contacts and rods retain their vertical force path in both modes. The coupled model adds bending about both section axes. Eccentric-load torsion and lateral-torsional buckling require additional assessment. Shear deformation uses independent directional energy-area approximations. The selected model is shown with the results. The moment, shear and deflection tabs provide vertical/lateral direction controls when coupled bending is enabled.

Coupled analysis of **Custom properties** requires Iyy, Iyz, centroid-to-left/right distances and lateral shear area when shear deformation is enabled. The calculated stress uses the bounding rectangle defined by the fiber distances. Empty corners can make this a conservative stress bound. Use a drawn outline for material-fiber peaks and check the curve resolution.

Geometry connectivity is checked with shear deformation on or off. Unsupported disconnected regions must be represented as separate members or a section containing their physical shear connection. Direct member bearing checks actual facing surfaces, including nested sections. Contact is discretized along the beam, so compare successively finer meshes for every new layout. Compare stress, vertical/lateral movement, rod forces and contact forces until they stabilize. Circle resolution controls a separate geometry approximation.

At startup, the app displays the agreed disclaimer and requires **OK** before the inputs become available. The acknowledgement lasts for the browser session. Importing a model preserves its entered values across subsequent edits.

## Results and calculation worksheet

The result tabs are **Bending moment, Shear force, Deflection, Stress, Forces and Calculations**. Graphs can show one beam or all beams, with critical labels and hover values. Stress can show the magnitude envelope or signed top/bottom values. Duplicate longitudinal positions in CSV data retain either side of point loads and section changes.

**Calculations** contains equations, numerical substitutions and boxed results, with whole-frame, beam, coil and rod free-body diagrams. It shows actual remaining-section properties, weight allocation, lifting reactions, rod tension/stress, critical member moments/stresses, deflection terms and equilibrium checks. Coil/rod selectors let you review each connection. Advanced numerical details are collapsed below the worked calculations.

Use **Check mesh with finer divisions** in Calculations to compare peak nominal stress, its location, movement, lifting and lateral reactions, rod tension and bearing resultants at a finer mesh (up to 400 divisions). The bearing moment about the origin helps detect a shift of the resultant. Change percentages use the absolute refined value as denominator and are omitted at near-zero denominators and for peak x. Equal peaks may exchange locations on symmetric members. A separate circle-resolution setting controls drawn-curve accuracy. Refinement of one does not replace checking the other.

Save a design as JSON and reopen it later. Chart and force data are downloadable as CSV. The frame example menu has been removed. Use **Saved designs** for individual JSON designs. Use the project controls at the top of the page for calculations within an assembly.

## Mechanical model and limits

The solver uses small-deflection, linearly elastic, variable-section beam elements, with optional shear deformation and optional coupled vertical/lateral bending. Section area, centroid, inertia, shear area and self-weight vary through coil cutouts, blocks and partial-length welded components. Coils are rigid vertical spacers. Coil/beam and beam/beam bearing is frictionless and compression-only; rods can go slack. Bearing faces must overlap in section depth.

Physical load, support and section boundaries are mesh stations. The requested number of divisions sets a target element length. Added stations can increase the actual element count. Each uniform load entry is a total signed force over its interval. The solver checks interval coverage and compares the factored input force and first moment with the assembled nodal forces and couples. The self-weight terms use the model’s own discretized volumes. Compare those weights separately with actual component weights.

A sparse mixed formulation solves for beam actions and nodal movements together. The active set starts with closed bearings and taut ties, then releases or restores constraints according to force and gap. A reference stiffness may select the position of unloaded free parts when the unregularized system fails. OSQP can predict another active set. A prediction alone cannot produce a reported result. The app checks equilibrium of the frame and individual members, end displacement recovery, gap and force compatibility, tie extension, and reference reactions.

The model allows one upper and one lower bearing per coil. It checks for uncut interference, ambiguity, disconnected section changes, unsupported rigid motions and collisions between coils along the calculated motion. Use another model for stacked coils transferring force to one another or simultaneous bearing on several transverse seats. The app rejects nodal movement over 10% of member length, coil travel over 10% of frame span, or nodal rotation over 0.1 rad. These are screens for gross violations of linear kinematics. They do not set design allowables or validate smaller motion.

The solver examines both sides of section steps and load jumps. It solves for stationary values on uniform sections and uses extra stations and local searches on changing sections. Unusual cuts still require targeted section checks and refinement. Check load and reaction totals, supports, seat clearances and bearing resultants as well as stress. Nodal bearing constraints do not resolve local contact pressure or guarantee continuous contact between stations.

Shear area uses a Jourawski energy estimate with shear assumed uniform across material width at each elevation. This is approximate for angles, HSS and built-up profiles. If a cut removes the complete section or leaves material separated by an unsupported vertical gap, the model is rejected. Deep undercut seats, local lips, disconnected material or other local load paths may require shell/solid analysis.

Normal lifting mode restrains vertical movement at the entered lifting points and leaves member rotations free; it assumes level lifting and ignores horizontal chain forces. It does not solve chain geometry or package tilt. With two holes, reactions satisfy external force/moment equilibrium. With more holes, their stiffness compatibility also matters. A layout requiring a downward chain reaction is rejected; the app does not automatically solve a different slack-chain or tilted rigging arrangement.

**Assume equal reactions** applies to the holes on the analyzed frame, separately from weight sharing between shipping frames. The external moment must balance that assumption. In equal-reaction mode, loads are prescribed at all holes and two reference elevations remove rigid motion; other lifting points may move, as with ideal equalizing rigging. An incompatible layout is flagged rather than balanced by an invented restraining moment.

This tool reports **nominal elastic beam demands**. Lifting capacity requires separate checks. It does not calculate local notch stress concentration, weld/HAZ capacity, lifting-hole strength, pad bending, tube ovalization, torsion, axial or lateral-torsional buckling, rigging loads or plastic redistribution. An elastic stress above the entered yield strength is flagged; its associated deformation/load redistribution has not been corrected for yielding. Deflection is movement relative to the lifting reference, including any settlement/contact movement, not just the member's local bow.

The earlier reports that used uncut beam sections are **not validation references** for these cut frames. The four-layer example includes the discussed 3,964.8 lbf package weight, but its geometry is illustrative and must not be treated as a confirmed reconstruction of the original CAD frame. Examples can exceed yield and are not qualified shipping designs.

## Technical references

- [Duke University: structural beam-element formulations](https://people.duke.edu/~hpgavin/StructuralDynamics/StructuralElements.pdf)
- [OSQP: quadratic-program formulation and optimality conditions](https://osqp.org/docs/solver/index.html)
- [SSAB: CSA G40.21 44W properties](https://www.ssab.com/en-ca/brands-and-products/commercial-steel/structural-steel/csa-g40-21-13/44w)
- [Portland Bolt: ASTM A193 size-dependent properties](https://www.portlandbolt.com/technical/specifications/astm-a193/)
- [Streamlit: components v2](https://docs.streamlit.io/develop/api-reference/custom-components/st.components.v2.component)
- [Shapely: geometric operations and curve approximation](https://shapely.readthedocs.io/en/stable/manual.html)
