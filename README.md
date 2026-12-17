# Engineering Calculators · Phase 2

This release adds projects to Coil Center of Gravity, Tube Load Analyzer and Shipping Frame Load Analyzer. The three calculators are independent. Each project can contain multiple named calculations of each type.

## Start the application

Extract the complete ZIP into a new folder. Keep the modules, assets and hidden .streamlit folder together. Open a terminal in the Engineering_Calculators folder containing app.py. The first installation needs Python 3.11 or newer and access to install the packages. Verification used Python 3.12 and Streamlit 1.68.

### Windows

Run these commands once in PowerShell.

```powershell
python -m venv .venv
.\.venv\Scripts\python.exe -m pip install -r requirements.txt
.\run_app.bat
```

On later starts, double-click run_app.bat. If you already use a configured Python environment, you can launch the extracted app directly with the last command below. Keep the terminal window open during use.

### Existing Python environment

```sh
python -m pip install -r requirements.txt
python -m streamlit run app.py
```

For a Streamlit deployment use app.py as the entry point. A hosted instance processes uploaded files on its server. For local project handling, run the app on your own computer.

## Work on an assembly

1. Acknowledge the engineering disclaimer. Enter a project name and choose **Create project**, or upload a previously downloaded project and select **Open project**.
2. On the project homepage, select any calculator card to start a new calculation. Select a saved name below a card to reopen it. A calculator never fills another calculator's inputs.
3. Give the calculation a name and select **Save**. You stay in the calculator. **Save** updates the open record, including any change to its name. A new name cannot overwrite another calculation in the same tool.
4. Use **Save As** to keep the original and create a separate editable copy. Enter the new name first or supply it when prompted. Further saves apply to the copy.
5. Select **← Home**. If changes are pending, save them or discard them. Use the menu beside a saved calculation to rename, duplicate or delete it. Deletion requires confirmation.
6. Select **Download project** on the project homepage. Keep the resulting .project.json file on your laptop. Upload this file next time. To switch projects, select **Projects**.

**Save updates the open session. Download project creates the file on your laptop.** Download a fresh copy after each group of edits and confirm the file is present before closing or refreshing the page. A fresh session cannot retrieve changes that were never downloaded. Previously downloaded copies remain unchanged.

The project file contains the names and editable inputs, including frame section drawings. Reopening a saved model recalculates the results using the current engine. Inputs can be saved before the calculation is complete. Complete the required fields to obtain results. A saved entry does not indicate engineering approval. A project file can be up to 25 MB.

### Existing frame JSON files

Create or open a project first. Choose the Shipping Frame Load Analyzer card and expand **Saved designs** in the sidebar. Upload the frame JSON and select **Load uploaded design**. Check the restored model, give it a calculation name and select **Save**. Repeat for other frames, then download the project from Home. **Save design JSON** exports just the active frame and remains useful for exchanging a single design. A standalone frame file can be up to 3 MB.

When reopening a legacy design, verify the actual bearing faces and any automatic flat-bar placement. Check previously filleted sketches against the drawing. The old editor may have deleted an arc that cannot be recovered from the saved outline.

## Enter dimensions and loads

The editable decimal fields accept 1.25, 1-1/4, 1+1/4, 1 1/4 and 5/4. Each displays 1.25 after Enter or when you leave the field. A leading minus applies to the entire mixed number, so -1-1/4 means -1.25. Use 1/4 for a quarter. The dash inside a mixed number separates whole and fractional parts. General arithmetic expressions and zero denominators are rejected. Use the indicated units without typing unit symbols. Integer counts and discrete choices retain their existing controls.

New beam sections start at 0° rotation. **Duplicate** on a coil or rod makes an independently editable copy with a new ID and name. Coordinates and properties start identical. Reposition the copy before calculating to avoid duplicate geometry.

## Engineering guides and checks

- [Coil Center of Gravity](docs/coil_cg.md)
- [Tube Load Analyzer](docs/tube_load.md)
- [Shipping Frame Load Analyzer](docs/shipping_frame.md)
- [Phase 2 test results and instructions](verification/VERIFICATION.md)
- [Phase 1 calculation verification](verification/PHASE1.md)

These are idealized engineering calculations. Verify the model assumptions, dimensions, loads, connections and applicable strength checks before use. A calculated nominal stress or movement alone cannot establish lifting capacity.
